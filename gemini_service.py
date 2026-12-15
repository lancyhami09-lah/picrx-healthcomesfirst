import difflib
import json
import mimetypes
import os
import re

from database import VALID_FOODS, VALID_FORMS

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

AMBIGUOUS_ABBREV_RE = re.compile(
    r"\b(OD|BD|TDS|TID|QID|HS|SOS|PRN|STAT)\b"
    r"|twice\s+(a\s+day|daily)"
    r"|once\s+(a\s+day|daily)"
    r"|thrice\s+(a\s+day|daily)"
    r"|three\s+times\s+(a\s+day|daily)",
    re.IGNORECASE,
)

EXPLICIT_SLOT_RE = re.compile(
    r"\d+(?:\.\d+|½|\/2)?\s*[-–/]\s*\d+(?:\.\d+|½|\/2)?\s*[-–/]\s*\d+(?:\.\d+|½|\/2)?"
    r"|\b(morning|afternoon|noon|night|evening|breakfast|lunch|dinner)\b",
    re.IGNORECASE,
)

SYSTEM_PROMPT = """You are a strict medical prescription transcription assistant for PicRx.
Your ONLY job is to transcribe what is visibly written on the prescription image (and optional OCR text).

CRITICAL SAFETY RULES:
1. Transcribe ONLY what is written. NEVER invent, guess, or "correct" medicine names, forms, or dosages.
2. Use null for anything unclear, illegible, or omitted.
3. List every unclear or missing field name in that medicine's "uncertain" array (possible values: "name", "form", "morning", "afternoon", "night", "food", "duration_days").
4. Abbreviations WITHOUT explicit time-of-day slots — including OD, BD, TDS, TID, QID, HS, SOS, PRN, "once daily", "twice a day", "thrice a day" — MUST leave "morning", "afternoon", and "night" as null and include "morning", "afternoon", "night" in "uncertain". Never guess which time slots an abbreviation means.
5. Only fill numeric quantities (such as 0, 0.5, 1, 1.5, 2) for "morning", "afternoon", "night" when explicit slots are written (e.g., "1-0-1", "1-1-1", or "1 morning, 1 night").
6. Valid "form" values: "tablet", "capsule", "syrup", "drops", "injection", "ointment", "inhaler", or null if unclear.
7. Valid "food" values: "before", "after", "with", "none", or null if unclear.
8. Never identify unknown pills and never modify or correct the doctor's prescription.

Return ONLY valid JSON:
{
  "doctor_name": string_or_null,
  "notes": string,
  "medicines": [
    {
      "name": string_or_null,
      "form": string_or_null,
      "morning": number_or_null,
      "afternoon": number_or_null,
      "night": number_or_null,
      "food": string_or_null,
      "duration_days": integer_or_null,
      "ongoing": boolean,
      "original_text": string,
      "notes": string,
      "uncertain": [string]
    }
  ]
}"""


def _fuzzy_matches_ocr(medicine_name, raw_ocr_text):
    if not raw_ocr_text or not raw_ocr_text.strip():
        return True, 1.0
    if not medicine_name or not medicine_name.strip():
        return False, 0.0

    ocr_lower = raw_ocr_text.lower()
    name_clean = re.sub(r"[^a-z0-9\s]", " ", medicine_name.lower()).strip()
    if not name_clean:
        return False, 0.0

    core_tokens = [
        t for t in name_clean.split()
        if not re.fullmatch(r"\d+(?:\.\d+)?(?:mg|mcg|g|ml|iu|%)?", t)
    ]
    core_name = " ".join(core_tokens) if core_tokens else name_clean

    if core_name in ocr_lower or name_clean in ocr_lower:
        return True, 1.0

    ocr_words = re.findall(r"[a-z0-9]+", ocr_lower)
    if not ocr_words:
        return False, 0.0

    candidates = list(ocr_words)
    for i in range(len(ocr_words) - 1):
        candidates.append(f"{ocr_words[i]} {ocr_words[i + 1]}")

    target = core_tokens[0] if core_tokens else name_clean
    best = 0.0
    for cand in candidates:
        s1 = difflib.SequenceMatcher(None, target, cand).ratio()
        if s1 > best:
            best = s1
        if len(core_tokens) > 1:
            s2 = difflib.SequenceMatcher(None, core_name, cand).ratio()
            if s2 > best:
                best = s2
    return best >= 0.65, best


def _safe_float(val):
    if val is None or val == "":
        return None
    try:
        num = float(str(val).replace("½", "0.5").strip())
        return round(num, 2) if num >= 0 else None
    except (ValueError, TypeError):
        return None


def _safe_int(val):
    if val is None or val == "":
        return None
    try:
        num = int(float(val))
        return num if num >= 0 else None
    except (ValueError, TypeError):
        return None


def apply_safety_guards(medicines, raw_ocr_text=""):
    guarded = []
    for raw in medicines or []:
        if not isinstance(raw, dict):
            continue

        uncertain = {
            str(u).strip()
            for u in (raw.get("uncertain") or [])
            if isinstance(u, str) and u.strip()
        }

        name = (raw.get("name") or "").strip() or None
        form_raw = (raw.get("form") or "").strip().lower()
        form = form_raw if form_raw in VALID_FORMS else None

        morning = _safe_float(raw.get("morning"))
        afternoon = _safe_float(raw.get("afternoon"))
        night = _safe_float(raw.get("night"))

        food_raw = (raw.get("food") or "").strip().lower()
        food = food_raw if food_raw in VALID_FOODS else None

        ongoing = bool(raw.get("ongoing"))
        duration_days = None if ongoing else _safe_int(raw.get("duration_days"))
        original_text = (raw.get("original_text") or "").strip()
        notes = (raw.get("notes") or "").strip()

        if not name:
            uncertain.add("name")
        if not form:
            uncertain.add("form")
        if not ongoing and duration_days is None:
            uncertain.add("duration_days")

        # Ambiguous abbreviations without explicit time slots must stay null & uncertain
        source_text = f"{original_text} {notes}".strip()
        if AMBIGUOUS_ABBREV_RE.search(source_text) and not EXPLICIT_SLOT_RE.search(source_text):
            morning = None
            afternoon = None
            night = None
            uncertain.update(["morning", "afternoon", "night"])
            msg = "Ambiguous abbreviation detected; exact time slots require staff verification."
            if msg not in notes:
                notes = f"{notes} {msg}".strip() if notes else msg

        for slot_name, slot_val in (("morning", morning), ("afternoon", afternoon), ("night", night)):
            if slot_val is None:
                uncertain.add(slot_name)

        # Hallucination guard against OCR text
        if name and raw_ocr_text and raw_ocr_text.strip():
            matched, _score = _fuzzy_matches_ocr(name, raw_ocr_text)
            if not matched:
                uncertain.add("name")
                warn = "Name did not fuzzy-match OCR text; verify carefully."
                if warn not in notes:
                    notes = f"{notes} {warn}".strip() if notes else warn

        guarded.append(
            {
                "name": name,
                "form": form,
                "morning": morning,
                "afternoon": afternoon,
                "night": night,
                "food": food,
                "duration_days": duration_days,
                "ongoing": ongoing,
                "tablet_photo_id": raw.get("tablet_photo_id"),
                "original_text": original_text,
                "notes": notes,
                "uncertain": sorted(uncertain),
            }
        )
    return guarded


def extract_prescription_with_gemini(image_path, raw_ocr_text=""):
    """
    Run Gemini Vision (temperature=0, JSON output) on a prescription image.
    Never crashes; returns {"success": bool, "notes": str, "medicines": list, "error": str|None}.
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"

    if not api_key or api_key == "your_gemini_api_key_here":
        return {
            "success": False,
            "notes": "",
            "medicines": [],
            "error": "GEMINI_API_KEY is not configured; staff will enter medicines manually.",
        }

    if genai is None or types is None:
        return {
            "success": False,
            "notes": "",
            "medicines": [],
            "error": "google-genai is not installed; staff will enter medicines manually.",
        }

    try:
        mime_type, _ = mimetypes.guess_type(image_path)
        if not mime_type or not mime_type.startswith("image/"):
            mime_type = "image/jpeg"

        with open(image_path, "rb") as f:
            image_bytes = f.read()

        prompt = "Transcribe this prescription strictly into the required JSON schema."
        if raw_ocr_text and raw_ocr_text.strip():
            prompt += f"\n\nOCR text reference (may contain OCR noise):\n{raw_ocr_text.strip()}"

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt,
            ],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0,
                response_mime_type="application/json",
            ),
        )

        raw_text = (response.text or "").strip()
        if raw_text.startswith("```"):
            raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text)
            raw_text = re.sub(r"\s*```$", "", raw_text)

        parsed = json.loads(raw_text)
        if not isinstance(parsed, dict):
            raise ValueError("Gemini output was not a JSON object.")

        medicines = apply_safety_guards(parsed.get("medicines") or [], raw_ocr_text=raw_ocr_text)
        return {
            "success": True,
            "doctor_name": (parsed.get("doctor_name") or "").strip() or None,
            "notes": (parsed.get("notes") or "").strip(),
            "medicines": medicines,
            "error": None,
        }
    except Exception as exc:
        return {
            "success": False,
            "doctor_name": None,
            "notes": "",
            "medicines": [],
            "error": f"AI extraction failed ({exc}); prescription marked unclear for manual staff review.",
        }
