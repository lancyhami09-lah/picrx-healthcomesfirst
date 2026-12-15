import argparse
import os
import re
import socket
import uuid
from datetime import date, datetime, timedelta

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)
from PIL import Image
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

import auth
import database as db
from gemini_service import extract_prescription_with_gemini
from ocr_service import extract_ocr_text
from seed import seed_if_empty

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

UPLOAD_ROOT = os.path.join(BASE_DIR, "uploads")
PRESCRIPTIONS_DIR = os.path.join(UPLOAD_ROOT, "prescriptions")
TABLETS_DIR = os.path.join(UPLOAD_ROOT, "tablets")
TTS_CACHE_DIR = os.path.join(UPLOAD_ROOT, "tts_cache")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
PHONE_RE = re.compile(r"^[+\d][\d\s\-()]{5,20}$")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "picrx-hackathon-secret-key")
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES

os.makedirs(PRESCRIPTIONS_DIR, exist_ok=True)
os.makedirs(TABLETS_DIR, exist_ok=True)
os.makedirs(TTS_CACHE_DIR, exist_ok=True)

TTS_DICTIONARY = {
    "en": {
        "voice_confirmed": "English selected.",
        "audio_enabled": "Voice and reminders are enabled.",
        "scan_rx_guide": "Place the prescription inside the frame and tap the camera button.",
        "scan_tablet_guide": "Prescription uploaded. Now take a photo of each tablet, or tap the green check mark to finish.",
        "tablet_saved": "Tablet photo saved. Take a photo of the next tablet, or tap the green check mark to finish.",
        "analysing_rx": "Analysing your prescription, please wait.",
        "schedule_ready": "Your medicines are ready.",
        "well_done": "Well done. Medicine recorded.",
        "dose_undone": "Medicine tick removed.",
        "days_left": "{n} days left for this medicine.",
        "last_day": "Last day for this medicine.",
        "finished_visit_doctor": "Medicine finished, please visit the doctor.",
        "finished_visit_pharmacy": "Medicine finished, please visit the pharmacy.",
        "visit_doctor_or_pharmacy": "Please visit the doctor or the pharmacy.",
        "course_ending": "One day left in your medicine course.",
        "course_finished": "Your medicine course is finished.",
        "visit_doctor": "Please visit your doctor.",
        "visit_pharmacy": "Please visit the pharmacy.",
        "visit_both": "Please visit your doctor and the pharmacy.",
        "error_generic": "Could not complete that action. Please try again.",
        "slot_morning": "Time for your morning medicines.",
        "slot_afternoon": "Time for your afternoon medicines.",
        "slot_night": "Time for your night medicines.",
        "food_question_morning": "Good morning. Did you eat your food?",
        "food_question_afternoon": "Good afternoon. Did you eat your food?",
        "food_question_night": "Good evening. Did you eat your food?",
        "eat_now": "Please eat your food now.",
        "asking_again_soon": "We will ask you again soon.",
        "take_tablets_now": "Please take these tablets now.",
        "take_before_food": "Take this tablet before your food.",
        "camera_blocked": "Camera permission blocked. Please allow camera access or tap the camera button.",
        "camera_not_available": "Live camera not available. Tap the camera button to take a photo.",
        "scan_again": "Please scan the prescription again clearly.",
    },
    "ta": {
        "voice_confirmed": "தமிழ் தேர்ந்தெடுக்கப்பட்டது.",
        "audio_enabled": "குரல் மற்றும் நினைவூட்டல் இயக்கப்பட்டது.",
        "scan_rx_guide": "மருந்துச் சீட்டை கட்டத்திற்குள் வைத்து கேமரா பொத்தானை அழுத்தவும்.",
        "scan_tablet_guide": "மருந்துச் சீட்டு அனுப்பப்பட்டது. இப்போது ஒவ்வொரு மாத்திரையையும் படம் எடுக்கவும் அல்லது பச்சை டிக் அழுத்தவும்.",
        "tablet_saved": "மாத்திரை படம் சேமிக்கப்பட்டது. அடுத்த மாத்திரையை படம் எடுக்கவும் அல்லது பச்சை டிக் அழுத்தவும்.",
        "analysing_rx": "உங்கள் மருந்துச் சீட்டை ஆய்வு செய்கிறோம், தயவுசெய்து காத்திருக்கவும்.",
        "schedule_ready": "உங்கள் மருந்து அட்டவணை தயாராக உள்ளது.",
        "well_done": "நன்று. மருந்து எடுத்துக்கொண்டதாக பதிவு செய்யப்பட்டது.",
        "dose_undone": "மருந்து பதிவு நீக்கப்பட்டது.",
        "days_left": "இந்த மருந்துக்கு இன்னும் {n} நாட்கள் உள்ளன.",
        "last_day": "இந்த மருந்துக்கு இன்று கடைசி நாள்.",
        "finished_visit_doctor": "மருந்து முடிந்துவிட்டது, தயவுசெய்து மருத்துவரைச் சந்திக்கவும்.",
        "finished_visit_pharmacy": "மருந்து முடிந்துவிட்டது, தயவுசெய்து மருந்தகத்திற்குச் செல்லவும்.",
        "visit_doctor_or_pharmacy": "தயவுசெய்து மருத்துவரை அல்லது மருந்தகத்தைச் சந்திக்கவும்.",
        "course_ending": "உங்கள் மருந்து காலம் முடிய இன்னும் ஒரு நாள் உள்ளது.",
        "course_finished": "உங்கள் மருந்து காலம் முடிந்துவிட்டது.",
        "visit_doctor": "தயவுசெய்து மருத்துவரைச் சந்திக்கவும்.",
        "visit_pharmacy": "தயவுசெய்து மருந்தகத்திற்குச் செல்லவும்.",
        "visit_both": "தயவுசெய்து மருத்துவரை அல்லது மருந்தகத்தைச் சந்திக்கவும்.",
        "error_generic": "செயல்பாடு தோல்வியடைந்தது. மீண்டும் முயற்சிக்கவும்.",
        "slot_morning": "காலை மருந்து எடுத்துக்கொள்ளும் நேரம்.",
        "slot_afternoon": "மதியம் மருந்து எடுத்துக்கொள்ளும் நேரம்.",
        "slot_night": "இரவு மருந்து எடுத்துக்கொள்ளும் நேரம்.",
        "food_question_morning": "காலை வணக்கம். சாப்பிட்டீர்களா?",
        "food_question_afternoon": "மதிய வணக்கம். சாப்பிட்டீர்களா?",
        "food_question_night": "மாலை வணக்கம். சாப்பிட்டீர்களா?",
        "eat_now": "தயவுசெய்து இப்போது சாப்பிடுங்கள்.",
        "asking_again_soon": "சிறிது நேரத்தில் மீண்டும் கேட்கிறோம்.",
        "take_tablets_now": "இப்போது இந்த மாத்திரைகளை எடுத்துக்கொள்ளுங்கள்.",
        "take_before_food": "சாப்பிடுவதற்கு முன் இந்த மாத்திரையை எடுத்துக்கொள்ளுங்கள்.",
        "camera_blocked": "கேமரா அனுமதி மறுக்கப்பட்டது. கேமரா பொத்தானை அழுத்தவும்.",
        "camera_not_available": "நேரடி கேமரா இல்லை. படம் எடுக்க கேமரா பொத்தானை அழுத்தவும்.",
        "scan_again": "மருந்துச் சீட்டை மீண்டும் தெளிவாகப் படம் எடுக்கவும்.",
    },
    "hi": {
        "voice_confirmed": "हिन्दी चुनी गई।",
        "audio_enabled": "आवाज और रिमाइंडर चालू हो गए हैं।",
        "scan_rx_guide": "प्रिस्क्रिप्शन को फ्रेम के अंदर रखें और कैमरा बटन दबाएं।",
        "scan_tablet_guide": "प्रिस्क्रिप्शन भेज दिया गया। अब हर गोली की फोटो लें या पूरा करने के लिए हरा टिक दबाएं।",
        "tablet_saved": "गोली की फोटो सेव हो गई। अगली गोली की फोटो लें या हरा टिक दबाएं।",
        "analysing_rx": "आपकी पर्ची की जांच हो रही है, कृपया प्रतीक्षा करें।",
        "schedule_ready": "आपकी दवाइयों की सूची तैयार है।",
        "well_done": "बहुत बढ़िया। दवाई दर्ज हो गई।",
        "dose_undone": "दवाई का निशान हटा दिया गया।",
        "days_left": "इस दवाई के लिए {n} दिन बाकी हैं।",
        "last_day": "इस दवाई का आज आखिरी दिन है।",
        "finished_visit_doctor": "दवाई समाप्त हो गई है, कृपया डॉक्टर से मिलें।",
        "finished_visit_pharmacy": "दवाई समाप्त हो गई है, कृपया फार्मेसी पर जाएं।",
        "visit_doctor_or_pharmacy": "कृपया डॉक्टर या फार्मेसी पर जाएं।",
        "course_ending": "आपका दवाई कोर्स समाप्त होने में एक दिन बाकी है।",
        "course_finished": "आपका दवाई कोर्स पूरा हो गया है।",
        "visit_doctor": "कृपया अपने डॉक्टर से मिलें।",
        "visit_pharmacy": "कृपया फार्मेसी पर जाएं।",
        "visit_both": "कृपया डॉक्टर या फार्मेसी पर जाएं।",
        "error_generic": "यह कार्य पूरा नहीं हो सका। कृपया फिर कोशिश करें।",
        "slot_morning": "सुबह की दवाई लेने का समय हो गया है।",
        "slot_afternoon": "दोपहर की दवाई लेने का समय हो गया है।",
        "slot_night": "रात की दवाई लेने का समय हो गया है।",
        "food_question_morning": "सुप्रभात। क्या आपने खाना खा लिया?",
        "food_question_afternoon": "नमस्ते। क्या आपने दोपहर का खाना खा लिया?",
        "food_question_night": "शुभ संध्या। क्या आपने रात का खाना खा लिया?",
        "eat_now": "कृपया अभी खाना खा लीजिए।",
        "asking_again_soon": "हम थोड़ी देर में फिर पूछेंगे।",
        "take_tablets_now": "कृपया अभी ये दवाइयाँ ले लीजिए।",
        "take_before_food": "खाना खाने से पहले यह दवाई लें।",
        "camera_blocked": "कैमरा अनुमति बंद है। कृपया अनुमति दें या कैमरा बटन दबाएं।",
        "camera_not_available": "लाइव कैमरा उपलब्ध नहीं है। फोटो लेने के लिए कैमरा बटन दबाएं।",
        "scan_again": "कृपया पर्चे की स्पष्ट फोटो दोबारा लें।",
    },
}

db.init_db()
seed_if_empty()


def _allowed_file(filename):
    if not filename or "." not in filename:
        return False
    return filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _save_validated_image(file_obj, subfolder):
    if not file_obj or not file_obj.filename:
        raise ValueError("No image file selected.")
    if not _allowed_file(file_obj.filename):
        raise ValueError("Unsupported file type. Allowed: png, jpg, jpeg, webp.")

    ext = secure_filename(file_obj.filename).rsplit(".", 1)[1].lower()
    fname = f"{uuid.uuid4().hex}.{ext}"
    target_dir = PRESCRIPTIONS_DIR if subfolder == "prescriptions" else TABLETS_DIR
    full_path = os.path.join(target_dir, fname)
    file_obj.save(full_path)

    try:
        with Image.open(full_path) as img:
            img.verify()
    except Exception:
        if os.path.exists(full_path):
            os.remove(full_path)
        raise ValueError("Uploaded file is not a valid image.")

    return f"{subfolder}/{fname}", full_path


def _parse_time_minutes(hhmm, fallback):
    try:
        h, m = str(hhmm).strip().split(":")
        hi, mi = int(h), int(m)
        if 0 <= hi <= 23 and 0 <= mi <= 59:
            return hi * 60 + mi
    except (ValueError, TypeError):
        pass
    return fallback


def _compute_slot_status(slot, time_str, is_taken, now_minutes):
    if is_taken:
        return "taken"
    defaults = {"morning": 8 * 60, "afternoon": 14 * 60, "night": 20 * 60}
    target = _parse_time_minutes(time_str, defaults[slot])
    if now_minutes < target:
        return "upcoming"
    if now_minutes <= target + 60:
        return "due"
    return "missed"


def _match_doctor_by_name(doctor_name):
    """Best-effort name match from extracted prescription text against staff doctors."""
    raw = (doctor_name or "").strip().lower()
    if not raw:
        return None
    cleaned = re.sub(r"\bdr\.?\b", "", raw).strip()
    tokens = [t for t in re.split(r"[^a-z0-9]+", cleaned) if len(t) >= 3]
    if not tokens:
        return None
    doctors = db.list_staff(role="doctor")
    for doc in doctors:
        dname = re.sub(r"\bdr\.?\b", "", (doc.get("name") or "").lower()).strip()
        if cleaned and (cleaned in dname or dname in cleaned):
            return doc["id"]
        doc_tokens = [t for t in re.split(r"[^a-z0-9]+", dname) if len(t) >= 3]
        if any(t in doc_tokens for t in tokens):
            return doc["id"]
    return None


def _is_dev_mode():
    return os.environ.get("PICRX_ENV", "").strip().lower() != "production"


def _resolve_sim_minutes(simtime_str):
    now_dt = datetime.now()
    if _is_dev_mode() and simtime_str:
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", simtime_str.strip())
        if m:
            hh, mm = int(m.group(1)), int(m.group(2))
            if 0 <= hh <= 23 and 0 <= mm <= 59:
                return hh * 60 + mm
    return now_dt.hour * 60 + now_dt.minute


def _compute_food_check_state(patient, active_medicines, taken_keys, simtime_str=None, fast_flag=False):
    """Evaluate food_logs across morning/afternoon/night and return current food-check phase."""
    today_str = date.today().isoformat()
    now_real = datetime.now()
    now_min = _resolve_sim_minutes(simtime_str)
    use_fast = _is_dev_mode() and bool(fast_flag)
    retry_seconds = 15 if use_fast else max(60, int(patient.get("food_retry_minutes") or 10) * 60)

    slot_windows = {
        "morning": (_parse_time_minutes(patient.get("morning_time"), 7 * 60), 11 * 60 + 59),
        "afternoon": (_parse_time_minutes(patient.get("afternoon_time"), 12 * 60), 16 * 60 + 59),
        "night": (_parse_time_minutes(patient.get("night_time"), 19 * 60), 23 * 60 + 59),
    }

    food_logs_map = db.get_food_logs_for_date(patient["id"], today_str)
    slot_food_status = {}
    active_food_check = None

    for slot in ("morning", "afternoon", "night"):
        start_min, end_min = slot_windows[slot]
        slot_meds = [m for m in active_medicines if m.get(slot) is not None and float(m[slot]) > 0]
        if not slot_meds:
            slot_food_status[slot] = "no_meds"
            continue

        before_meds = [m for m in slot_meds if (m.get("food") or "").lower() == "before"]
        after_meds = [m for m in slot_meds if (m.get("food") or "").lower() != "before"]
        untaken_before = [m for m in before_meds if f"{m['id']}:{slot}" not in taken_keys]
        untaken_after = [m for m in after_meds if f"{m['id']}:{slot}" not in taken_keys]

        flog = food_logs_map.get(slot)

        # Mark missed if period ended without 'yes' and without 3 'no' answers
        if now_min > end_min:
            if flog and flog.get("answer") == "yes":
                slot_food_status[slot] = "yes"
            elif flog and flog.get("answer") == "no" and flog.get("attempts", 0) >= 3:
                slot_food_status[slot] = "stopped"
            elif after_meds:
                if not flog or flog.get("answer") != "missed":
                    flog = db.upsert_food_log(
                        patient["id"],
                        slot,
                        today_str,
                        flog["attempts"] if flog else 0,
                        now_real.strftime("%Y-%m-%d %H:%M:%S"),
                        "missed",
                        None,
                    )
                slot_food_status[slot] = "missed"
            else:
                slot_food_status[slot] = "completed"
            continue

        if now_min < start_min:
            slot_food_status[slot] = "upcoming"
            continue

        # Inside active window [start_min, end_min]
        if flog and flog.get("answer") == "yes":
            slot_food_status[slot] = "yes"
            if untaken_after:
                active_food_check = {
                    "slot": slot,
                    "phase": "take_after_tablets",
                    "attempts": flog.get("attempts", 0),
                    "retry_seconds": retry_seconds,
                    "medicines": untaken_after,
                }
        elif flog and flog.get("answer") == "no" and flog.get("attempts", 0) >= 3:
            slot_food_status[slot] = "stopped"
            active_food_check = {
                "slot": slot,
                "phase": "stopped_eat_only",
                "attempts": flog["attempts"],
                "retry_seconds": retry_seconds,
                "medicines": [],
            }
        elif untaken_before:
            slot_food_status[slot] = "before_food"
            active_food_check = {
                "slot": slot,
                "phase": "before_food",
                "attempts": flog.get("attempts", 0) if flog else 0,
                "retry_seconds": retry_seconds,
                "medicines": untaken_before,
            }
        elif not after_meds:
            slot_food_status[slot] = "completed"
        elif flog and flog.get("answer") == "no" and flog.get("next_ask_at"):
            next_dt = datetime.fromisoformat(flog["next_ask_at"])
            if now_real < next_dt:
                secs_left = max(1, int((next_dt - now_real).total_seconds()))
                slot_food_status[slot] = "wait_eat"
                active_food_check = {
                    "slot": slot,
                    "phase": "wait_eat",
                    "attempts": flog.get("attempts", 1),
                    "seconds_until_next_ask": secs_left,
                    "next_ask_at": flog["next_ask_at"],
                    "retry_seconds": retry_seconds,
                    "medicines": [],
                }
            else:
                slot_food_status[slot] = "meal_question"
                active_food_check = {
                    "slot": slot,
                    "phase": "meal_question",
                    "attempts": flog.get("attempts", 1),
                    "retry_seconds": retry_seconds,
                    "medicines": [],
                }
        else:
            slot_food_status[slot] = "meal_question"
            active_food_check = {
                "slot": slot,
                "phase": "meal_question",
                "attempts": flog.get("attempts", 0) if flog else 0,
                "retry_seconds": retry_seconds,
                "medicines": [],
            }

    return active_food_check, slot_food_status


@app.context_processor
def inject_staff_globals():
    return {
        "current_staff": auth.current_staff(),
    }


@app.errorhandler(RequestEntityTooLarge)
def handle_too_large(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "File is too large. Maximum allowed size is 10 MB."}), 413
    return "File too large (max 10 MB).", 413


# ---------------------------
# Common Login & Auth Routes
# ---------------------------


@app.route("/")
def root_redirect():
    if auth.current_patient():
        return redirect(url_for("patient_home"))
    if auth.current_staff():
        return redirect(url_for("staff_dashboard"))
    return redirect(url_for("login_page"))


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/logout")
def logout_page():
    auth.logout_session()
    return redirect(url_for("login_page"))


@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    auth.logout_session()
    return jsonify({"ok": True, "redirect": "/login"})


@app.route("/api/auth/patient/login", methods=["POST"])
def api_patient_login():
    data = request.get_json(silent=True) or {}
    phone = db.normalize_phone(data.get("phone"))
    pin = str(data.get("pin") or "").strip()
    lang = data.get("language")

    if not phone or len(pin) != 4 or not pin.isdigit():
        return jsonify({"error": "Invalid phone or PIN"}), 400

    patient = db.get_patient_auth_by_phone(phone)
    if not patient or not auth.verify_secret(patient["pin_hash"], pin):
        return jsonify({"error": "Incorrect phone or PIN"}), 401

    if lang in db.VALID_LANGUAGES and lang != patient["language"]:
        patient = db.update_patient(patient["id"], {"language": lang})
    else:
        patient = db.get_patient_by_id(patient["id"])

    auth.login_patient_session(patient)
    return jsonify({"patient": patient, "redirect": "/patient"})


@app.route("/api/auth/patient/register", methods=["POST"])
def api_patient_register():
    data = request.get_json(silent=True) or {}
    phone = db.normalize_phone(data.get("phone"))
    pin = str(data.get("pin") or "").strip()
    lang = data.get("language") if data.get("language") in db.VALID_LANGUAGES else "en"

    if len(phone) < 6:
        return jsonify({"error": "Invalid phone number"}), 400
    if len(pin) != 4 or not pin.isdigit():
        return jsonify({"error": "PIN must be 4 digits"}), 400

    if db.get_patient_auth_by_phone(phone):
        return jsonify({"error": "Phone already registered"}), 409

    patient = db.create_patient(
        phone=phone,
        pin_hash=auth.hash_secret(pin),
        name=f"Patient {phone[-4:]}",
        language=lang,
    )
    auth.login_patient_session(patient)
    return jsonify({"patient": patient, "redirect": "/patient"}), 201


@app.route("/api/auth/staff/login", methods=["POST"])
def api_staff_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = str(data.get("password") or "")
    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400

    staff = db.get_staff_auth_by_username(username)
    if not staff or not auth.verify_secret(staff["password_hash"], password):
        return jsonify({"error": "Invalid username or password."}), 401

    auth.login_staff_session(staff)
    return jsonify(
        {
            "staff": {
                "id": staff["id"],
                "username": staff["username"],
                "name": staff["name"],
                "role": staff["role"],
            },
            "redirect": "/staff",
        }
    )


# ---------------------------
# Protected Uploads Serving
# ---------------------------


@app.route("/uploads/<subdir>/<filename>")
def serve_upload(subdir, filename):
    if subdir not in ("prescriptions", "tablets"):
        abort(404)
    safe_name = os.path.basename(filename)
    rel_path = f"{subdir}/{safe_name}"

    staff = auth.current_staff()
    patient = auth.current_patient()
    if not staff and not patient:
        abort(401)

    if patient and not staff:
        # Enforce patient isolation: patient can only view their own uploaded images
        with db.get_db() as conn:
            if subdir == "prescriptions":
                hit = conn.execute(
                    "SELECT 1 FROM prescriptions WHERE image_path = ? AND patient_id = ?",
                    (rel_path, patient["id"]),
                ).fetchone()
            else:
                hit = conn.execute(
                    "SELECT 1 FROM tablet_photos WHERE image_path = ? AND patient_id = ?",
                    (rel_path, patient["id"]),
                ).fetchone()
            if not hit:
                abort(403)

    target_dir = PRESCRIPTIONS_DIR if subdir == "prescriptions" else TABLETS_DIR
    return send_from_directory(target_dir, safe_name)


# ---------------------------
# Patient Portal Routes & APIs (Zero Text UI)
# ---------------------------


@app.route("/patient")
@auth.patient_required
def patient_home(patient):
    return render_template("patient/home.html", patient_id=patient["id"], initial_lang=patient["language"])


@app.route("/patient/scan")
@auth.patient_required
def patient_scan(patient):
    return render_template("patient/scan.html", patient_id=patient["id"], initial_lang=patient["language"])


@app.route("/api/patient/language", methods=["POST", "PUT"])
@auth.patient_required
def api_patient_language(patient):
    data = request.get_json(silent=True) or {}
    lang = data.get("language")
    if lang not in db.VALID_LANGUAGES:
        return jsonify({"error": "Invalid language"}), 400
    updated = db.update_patient(patient["id"], {"language": lang})
    return jsonify({"language": updated["language"]})


@app.route("/api/tts", methods=["GET"])
@auth.patient_required
def api_patient_tts(_patient):
    lang = (request.args.get("lang") or "en").strip().lower()
    key = (request.args.get("key") or "").strip()
    n_raw = (request.args.get("n") or "").strip()

    if lang not in db.VALID_LANGUAGES:
        return jsonify({"error": "Invalid language"}), 400
    lang_dict = TTS_DICTIONARY.get(lang, {})
    if key not in lang_dict:
        return jsonify({"error": "Unknown TTS key"}), 400

    n_val = ""
    if n_raw:
        if not n_raw.isdigit():
            return jsonify({"error": "Numeric parameter n required"}), 400
        n_val = str(int(n_raw))

    text = lang_dict[key].replace("{n}", n_val or "0")
    safe_key = re.sub(r"[^a-z0-9_]", "_", key)
    cache_name = f"{lang}_{safe_key}_{n_val or 'x'}.mp3"
    cache_path = os.path.join(TTS_CACHE_DIR, cache_name)

    if not os.path.exists(cache_path):
        if gTTS is None:
            return jsonify({"error": "gTTS not installed"}), 503
        try:
            tts = gTTS(text=text, lang=lang)
            tts.save(cache_path)
        except Exception as exc:
            if os.path.exists(cache_path):
                try:
                    os.remove(cache_path)
                except OSError:
                    pass
            return jsonify({"error": f"TTS generation failed: {exc}"}), 503

    return send_file(cache_path, mimetype="audio/mpeg")


@app.route("/api/patient/state", methods=["GET"])
@auth.patient_required
def api_patient_state(patient):
    today_d = date.today()
    today_str = today_d.isoformat()
    settings = db.get_settings()

    all_rxs = db.list_prescriptions(patient_id=patient["id"])
    unclear_rxs = [r for r in all_rxs if r["status"] == "unclear"]
    published_rxs = [r for r in all_rxs if r["status"] == "published"]

    logs_today = db.get_intake_logs_between(today_str, today_str, patient_id=patient["id"])
    taken_keys = sorted({f"{l['medicine_id']}:{l['slot']}" for l in logs_today})

    active_medicines = []
    course_alerts = []

    for rx in published_rxs:
        start_str = rx.get("start_date")
        doc_phone = (rx.get("doctor") or {}).get("phone") or patient.get("doctor_phone") or ""
        rx_alert_state = rx.get("alert_state") or "active"
        rx_dismissed_at = (rx.get("alert_dismissed_at") or "")[:10]

        tier_meds = {"finished": [], "1day": [], "3day": []}

        for med in rx.get("medicines") or []:
            course = db.compute_medicine_course(med, start_str, today_d)
            med_payload = {
                "id": med["id"],
                "prescription_id": rx["id"],
                "name": med["name"],
                "form": med["form"],
                "morning": med["morning"],
                "afternoon": med["afternoon"],
                "night": med["night"],
                "food": med["food"],
                "duration_days": med["duration_days"],
                "ongoing": course["ongoing"],
                "days_remaining": course["days_remaining"],
                "alert_tier": course["alert_tier"],
                "tablet_photo_url": (
                    f"/uploads/{med['tablet_photo_path']}" if med.get("tablet_photo_path") else None
                ),
            }
            if not course["is_finished"]:
                active_medicines.append(med_payload)

            if course["alert_tier"] in tier_meds:
                tier_meds[course["alert_tier"]].append(med_payload)

        # Highest urgency tier for this prescription: finished > 1day > 3day
        top_tier = None
        if tier_meds["finished"]:
            top_tier = "finished"
        elif tier_meds["1day"]:
            top_tier = "1day"
        elif tier_meds["3day"]:
            top_tier = "3day"

        if top_tier and rx_alert_state != "contacted":
            should_show = False
            if top_tier == "3day":
                should_show = rx_alert_state == "active"
            elif top_tier == "1day":
                should_show = rx_alert_state in ("active", "3day")
            elif top_tier == "finished":
                # Cleared permanently once patient taps Done (alert_state == 'finished')
                should_show = rx_alert_state != "finished"

            if should_show:
                trigger_meds = tier_meds[top_tier]
                days_val = 0 if top_tier == "finished" else min(m["days_remaining"] for m in trigger_meds)
                course_alerts.append(
                    {
                        "prescription_id": rx["id"],
                        "tier": top_tier,
                        "days_remaining": days_val,
                        "follow_up": rx.get("follow_up") or "none",
                        "doctor_phone": doc_phone,
                        "pharmacy_phone": settings.get("pharmacy_phone", ""),
                        "medicines": trigger_meds,
                    }
                )

    doctor_phone = patient.get("doctor_phone") or ""
    if not doctor_phone and published_rxs:
        doctor_phone = (published_rxs[0].get("doctor") or {}).get("phone") or ""

    simtime_str = request.args.get("simtime", "").strip()
    fast_flag = request.args.get("fast", "") == "1"
    active_food_check, slot_food_status = _compute_food_check_state(
        patient, active_medicines, set(taken_keys), simtime_str=simtime_str, fast_flag=fast_flag
    )

    return jsonify(
        {
            "patient": {
                "id": patient["id"],
                "language": patient["language"],
                "morning_time": patient["morning_time"],
                "afternoon_time": patient["afternoon_time"],
                "night_time": patient["night_time"],
                "food_retry_minutes": patient.get("food_retry_minutes", 10),
            },
            "today": today_str,
            "unclear_count": len(unclear_rxs),
            "published_count": len(published_rxs),
            "latest_published_id": published_rxs[0]["id"] if published_rxs else None,
            "active_medicines": active_medicines,
            "taken_keys": taken_keys,
            "course_alerts": course_alerts,
            "food_check": active_food_check,
            "slot_food_status": slot_food_status,
            "call_contacts": {
                "doctor_phone": doctor_phone,
                "pharmacy_phone": settings.get("pharmacy_phone", ""),
            },
        }
    )


@app.route("/api/patient/food-check", methods=["POST"])
@auth.patient_required
def api_patient_food_check(patient):
    data = request.get_json(silent=True) or {}
    slot = (data.get("slot") or "").strip().lower()
    answer = (data.get("answer") or "").strip().lower()
    fast_flag = _is_dev_mode() and bool(data.get("fast"))
    today_str = date.today().isoformat()

    if slot not in db.VALID_SLOTS:
        return jsonify({"error": "Invalid slot"}), 400
    if answer not in ("yes", "no"):
        return jsonify({"error": "Answer must be yes or no"}), 400

    now_real = datetime.now()
    existing = db.get_food_log(patient["id"], slot, today_str)
    attempts = (existing["attempts"] if existing else 0) + 1
    answered_at = now_real.strftime("%Y-%m-%d %H:%M:%S")

    if answer == "yes":
        log = db.upsert_food_log(patient["id"], slot, today_str, attempts, answered_at, "yes", None)
        return jsonify({"food_log": log, "phase": "take_after_tablets"})

    # Answer == 'no'
    if attempts >= 3:
        log = db.upsert_food_log(patient["id"], slot, today_str, attempts, answered_at, "no", None)
        return jsonify({"food_log": log, "phase": "stopped_eat_only"})

    retry_sec = 15 if fast_flag else max(60, int(patient.get("food_retry_minutes") or 10) * 60)
    next_ask = (now_real + timedelta(seconds=retry_sec)).isoformat(timespec="seconds")
    log = db.upsert_food_log(patient["id"], slot, today_str, attempts, answered_at, "no", next_ask)
    return jsonify(
        {
            "food_log": log,
            "phase": "wait_eat",
            "seconds_until_next_ask": retry_sec,
        }
    )


@app.route("/api/patient/alerts/<int:rx_id>/dismiss", methods=["POST"])
@auth.patient_required
def api_patient_dismiss_alert(patient, rx_id):
    rx = db.get_prescription(rx_id)
    if not rx:
        return jsonify({"error": "Prescription not found"}), 404
    if rx["patient_id"] != patient["id"]:
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    tier = (data.get("tier") or "").strip().lower()
    if tier not in ("3day", "1day", "finished"):
        return jsonify({"error": "Invalid alert tier"}), 400

    db.dismiss_prescription_alert(rx_id, tier, date.today().isoformat())
    return jsonify({"ok": True, "alert_state": tier})


@app.route("/api/patient/prescriptions/upload", methods=["POST"])
@auth.patient_required
def api_patient_upload_prescription(patient):
    if "image" not in request.files:
        return jsonify({"error": "No prescription image uploaded"}), 400

    try:
        rel_path, full_path = _save_validated_image(request.files["image"], "prescriptions")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    ocr_res = extract_ocr_text(full_path)
    raw_ocr = ocr_res.get("text", "") if ocr_res.get("success") else ""

    ai_res = extract_prescription_with_gemini(full_path, raw_ocr_text=raw_ocr)
    notes = []
    if not ocr_res.get("success") and ocr_res.get("error"):
        notes.append(ocr_res["error"])
    if not ai_res.get("success") and ai_res.get("error"):
        notes.append(ai_res["error"])
    if ai_res.get("notes"):
        notes.append(ai_res["notes"])

    ai_medicines = ai_res.get("medicines") or []
    matched_doc_id = _match_doctor_by_name(ai_res.get("doctor_name")) or patient.get("assigned_doctor_id")

    # Never guess safeguard: auto-publish ONLY when extraction succeeded,
    # produced >=1 complete medicine with zero uncertain flags, and passed OCR fuzzy check.
    can_auto_publish = bool(ai_res.get("success") and ai_medicines)
    if can_auto_publish:
        for med in ai_medicines:
            if med.get("uncertain"):
                can_auto_publish = False
                break
    if can_auto_publish:
        ok_valid, _reason = db.is_prescription_complete_and_valid({"medicines": ai_medicines})
        if not ok_valid:
            can_auto_publish = False

    medicines = ai_medicines
    if not medicines:
        medicines = [
            {
                "name": None,
                "form": None,
                "morning": None,
                "afternoon": None,
                "night": None,
                "food": None,
                "duration_days": None,
                "ongoing": False,
                "original_text": "",
                "notes": "",
                "uncertain": ["name", "form", "morning", "afternoon", "night", "duration_days"],
            }
        ]

    today_iso = date.today().isoformat()
    rx_status = "published" if can_auto_publish else "unclear"
    rx = db.create_prescription(
        patient_id=patient["id"],
        doctor_id=matched_doc_id,
        image_path=rel_path,
        raw_ocr_text=raw_ocr,
        ai_note=" | ".join(notes),
        medicines=medicines,
        status=rx_status,
        start_date=today_iso if can_auto_publish else None,
        follow_up="both",
    )

    return jsonify(
        {
            "prescription_id": rx["id"],
            "status": rx["status"],
            "auto_published": can_auto_publish,
        }
    ), 201


@app.route("/api/patient/prescriptions/<int:rx_id>/tablet-photo", methods=["POST"])
@auth.patient_required
def api_patient_upload_tablet_photo(patient, rx_id):
    rx = db.get_prescription(rx_id)
    if not rx:
        return jsonify({"error": "Prescription not found"}), 404
    if rx["patient_id"] != patient["id"]:
        return jsonify({"error": "Forbidden"}), 403

    if "image" not in request.files:
        return jsonify({"error": "No tablet image uploaded"}), 400

    try:
        rel_path, _full_path = _save_validated_image(request.files["image"], "tablets")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    # Store tablet photo as patient's own reference ONLY — never run OCR or AI on tablet photos
    tp = db.add_tablet_photo(rx_id, patient["id"], rel_path)
    return jsonify({"tablet_photo": tp}), 201


@app.route("/api/patient/intake", methods=["POST"])
@auth.patient_required
def api_patient_intake(patient):
    data = request.get_json(silent=True) or {}
    rx_id = data.get("prescription_id")
    med_id = data.get("medicine_id")
    slot = (data.get("slot") or "").strip().lower()
    action = (data.get("action") or "take").strip().lower()
    log_date = (data.get("log_date") or date.today().isoformat()).strip()

    if slot not in db.VALID_SLOTS:
        return jsonify({"error": "Invalid slot"}), 400

    rx = db.get_prescription(rx_id)
    if not rx:
        return jsonify({"error": "Prescription not found"}), 404
    if rx["patient_id"] != patient["id"]:
        return jsonify({"error": "Forbidden"}), 403
    if rx["status"] != "published":
        return jsonify({"error": "Unpublished prescription cannot be accessed or logged"}), 403

    med = next((m for m in rx["medicines"] if m["id"] == med_id), None)
    if not med:
        return jsonify({"error": "Medicine not found"}), 404
    if not med.get(slot) or float(med[slot]) <= 0:
        return jsonify({"error": "Dose not scheduled for this slot"}), 400

    if action == "undo":
        db.undo_intake(med_id, slot, log_date)
        return jsonify({"status": "undone", "medicine_id": med_id, "slot": slot})

    db.log_intake(patient["id"], rx_id, med_id, slot, log_date)
    return jsonify({"status": "taken", "medicine_id": med_id, "slot": slot})


# ---------------------------
# Staff Portal Page Routes
# ---------------------------


@app.route("/staff")
@auth.staff_required()
def staff_dashboard(_staff):
    return render_template("staff/dashboard.html")


@app.route("/staff/patients")
@auth.staff_required()
def staff_patients_page(_staff):
    return render_template("staff/patients.html")


@app.route("/staff/patients/<int:patient_id>")
@auth.staff_required()
def staff_patient_record_page(_staff, patient_id):
    patient = db.get_patient_by_id(patient_id)
    if not patient:
        abort(404)
    return render_template("staff/patient_record.html", patient_id=patient_id)


@app.route("/staff/doctors")
@auth.staff_required("admin")
def staff_doctors_page(_staff):
    return render_template("staff/doctors.html")


# ---------------------------
# Staff Portal APIs
# ---------------------------


@app.route("/api/staff/dashboard", methods=["GET"])
@auth.staff_required()
def api_staff_dashboard(staff):
    published = db.list_prescriptions(status="published")
    recent_uploads = db.list_prescriptions(limit=8)
    total_patients = len(db.search_patients(""))
    active_doctors = sum(1 for d in db.list_staff(role="doctor") if d.get("available"))

    today_d = date.today()
    today_str = today_d.isoformat()
    logs_today = db.get_intake_logs_between(today_str, today_str)
    taken_set = {(l["medicine_id"], l["slot"]) for l in logs_today}

    now_dt = datetime.now()
    now_min = now_dt.hour * 60 + now_dt.minute
    missed_today = 0

    for rx in published:
        pat = rx.get("patient") or {}
        slot_times = {
            "morning": pat.get("morning_time", "07:00"),
            "afternoon": pat.get("afternoon_time", "12:00"),
            "night": pat.get("night_time", "19:00"),
        }
        for med in rx.get("medicines") or []:
            cinfo = db.compute_medicine_course(med, rx.get("start_date"), today_d)
            if cinfo["is_finished"]:
                continue
            for slot in db.VALID_SLOTS:
                if med.get(slot) is not None and float(med[slot]) > 0:
                    st = _compute_slot_status(slot, slot_times[slot], (med["id"], slot) in taken_set, now_min)
                    if st == "missed":
                        missed_today += 1

    return jsonify(
        {
            "staff": staff,
            "counts": {
                "total_patients": total_patients,
                "active_doctors": active_doctors,
                "missed_today": missed_today,
            },
            "recent_uploads": recent_uploads,
        }
    )


@app.route("/api/staff/self/availability", methods=["POST"])
@auth.staff_required()
def api_staff_toggle_self_availability(staff):
    data = request.get_json(silent=True) or {}
    new_avail = bool(data.get("available")) if "available" in data else (not bool(staff["available"]))
    updated = db.update_staff(staff["id"], {"available": new_avail})
    return jsonify({"staff": updated})


@app.route("/api/staff/medicines/<int:med_id>", methods=["PUT"])
@auth.staff_required("admin", "doctor", "pharmacist")
def api_staff_edit_medicine(staff, med_id):
    data = request.get_json(silent=True) or {}
    try:
        updated_rx, err = db.update_medicine_with_audit(med_id, staff["id"], staff["name"], data)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    if err and err.startswith("Medicine not found"):
        return jsonify({"error": err}), 404
    if err:
        return jsonify({"error": err}), 400
    return jsonify({"prescription": updated_rx, "auto_published": updated_rx["status"] == "published"})


@app.route("/api/staff/patients", methods=["GET"])
@auth.staff_required()
def api_staff_search_patients(_staff):
    q = request.args.get("q", "")
    return jsonify({"patients": db.search_patients(q)})


@app.route("/api/staff/patients/<int:patient_id>", methods=["GET"])
@auth.staff_required()
def api_staff_patient_record(staff, patient_id):
    patient = db.get_patient_by_id(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    # Shared records & cross-doctor cover check
    cover_banner = None
    usual_doc_id = patient.get("assigned_doctor_id")
    usual_doc_name = patient.get("doctor_name") or ""
    usual_doc_available = patient.get("doctor_available")

    if staff["role"] == "doctor" and usual_doc_id and usual_doc_id != staff["id"]:
        db.log_cross_doctor_access(
            staff_id=staff["id"],
            staff_name=staff["name"],
            patient_id=patient_id,
            usual_doctor_id=usual_doc_id,
            usual_doctor_name=usual_doc_name,
        )
        if usual_doc_available == 0:
            cover_banner = f"{usual_doc_name} is unavailable, you are viewing as cover"
        else:
            cover_banner = f"Viewing cross-doctor record (usual doctor: {usual_doc_name}). Access logged."

    rxs = db.list_prescriptions(patient_id=patient_id)
    today_d = date.today()
    today_str = today_d.isoformat()

    # Group prescriptions by prescribing doctor
    grouped = {}
    current_meds = []
    past_meds = []
    published_dose_keys = set()
    published_rxs = [r for r in rxs if r["status"] == "published"]

    for rx in rxs:
        dname = (rx.get("doctor") or {}).get("name") or "Unassigned Doctor"
        grouped.setdefault(dname, []).append(rx)

        if rx["status"] == "published":
            for med in rx.get("medicines") or []:
                cinfo = db.compute_medicine_course(med, rx.get("start_date"), today_d)
                entry = {
                    **med,
                    **cinfo,
                    "prescription_id": rx["id"],
                    "doctor_name": dname,
                }
                if cinfo["is_finished"]:
                    past_meds.append(entry)
                else:
                    current_meds.append(entry)
                for s in db.VALID_SLOTS:
                    if med.get(s) is not None and float(med[s]) > 0:
                        published_dose_keys.add((med["id"], s))

    # 7-day adherence chart for this patient
    start_day = today_d - timedelta(days=6)
    logs_7d = db.get_intake_logs_between(start_day.isoformat(), today_str, patient_id=patient_id)
    adherence = []
    for offset in range(6, -1, -1):
        d = today_d - timedelta(days=offset)
        d_str = d.isoformat()
        taken_cnt = sum(
            1 for l in logs_7d if l["log_date"] == d_str and (l["medicine_id"], l["slot"]) in published_dose_keys
        )
        expected_cnt = 0
        for rx in published_rxs:
            sd = (rx.get("start_date") or today_str)[:10]
            if sd <= d_str:
                for med in rx.get("medicines") or []:
                    cinfo = db.compute_medicine_course(med, rx.get("start_date"), d)
                    if not cinfo["is_finished"] or (cinfo["end_date"] and cinfo["end_date"] >= d_str):
                        for s in db.VALID_SLOTS:
                            if med.get(s) is not None and float(med[s]) > 0:
                                expected_cnt += 1
        if taken_cnt > expected_cnt:
            expected_cnt = taken_cnt
        rate = round((taken_cnt / expected_cnt) * 100) if expected_cnt > 0 else 0
        adherence.append(
            {
                "date": d_str,
                "label": d.strftime("%a %m/%d"),
                "taken": taken_cnt,
                "expected": expected_cnt,
                "rate": min(rate, 100),
            }
        )

    visits = db.list_patient_visits(patient_id)
    food_logs = db.list_food_logs_for_patient(patient_id)
    edit_logs = db.list_edit_logs_for_patient(patient_id)

    return jsonify(
        {
            "patient": patient,
            "cover_banner": cover_banner,
            "prescriptions": rxs,
            "grouped_prescriptions": [{"doctor_name": k, "prescriptions": v} for k, v in grouped.items()],
            "visits": visits,
            "food_logs": food_logs,
            "edit_logs": edit_logs,
            "adherence_7_days": adherence,
            "current_medicines": current_meds,
            "past_medicines": past_meds,
        }
    )


@app.route("/api/staff/patients/<int:patient_id>/settings", methods=["PUT"])
@auth.staff_required()
def api_staff_update_patient_settings(_staff, patient_id):
    patient = db.get_patient_by_id(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    data = request.get_json(silent=True) or {}
    updates = {}
    for k in ("morning_time", "afternoon_time", "night_time"):
        if k in data and data[k]:
            if not re.fullmatch(r"\d{2}:\d{2}", str(data[k]).strip()):
                return jsonify({"error": f"Invalid time format for {k}."}), 400
            updates[k] = str(data[k]).strip()

    if "food_retry_minutes" in data and data["food_retry_minutes"] is not None:
        try:
            rm = int(data["food_retry_minutes"])
            if not (1 <= rm <= 60):
                return jsonify({"error": "Retry minutes must be between 1 and 60."}), 400
            updates["food_retry_minutes"] = rm
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid food_retry_minutes."}), 400

    updated = db.update_patient(patient_id, updates)
    return jsonify({"patient": updated})


@app.route("/api/staff/doctors", methods=["GET"])
@auth.staff_required("admin")
def api_admin_list_staff(_staff):
    return jsonify(
        {
            "staff": db.list_staff(),
            "settings": db.get_settings(),
            "access_log": db.list_access_logs(),
        }
    )


@app.route("/api/staff/doctors", methods=["POST"])
@auth.staff_required("admin")
def api_admin_create_staff(_staff):
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = str(data.get("password") or "")
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    role = (data.get("role") or "doctor").strip().lower()

    if not username or not password or not name or not phone:
        return jsonify({"error": "Username, password, name, and phone are required."}), 400
    if not PHONE_RE.match(phone):
        return jsonify({"error": "Invalid phone number format."}), 400
    if role not in db.VALID_STAFF_ROLES:
        return jsonify({"error": "Invalid role."}), 400
    if db.is_username_taken(username):
        return jsonify({"error": "Username already exists."}), 409

    created = db.create_staff(
        username=username,
        password_hash=auth.hash_secret(password),
        name=name,
        role=role,
        specialty=data.get("specialty", ""),
        phone=phone,
        clinic=data.get("clinic", ""),
        available=data.get("available", True),
    )
    return jsonify({"staff": created}), 201


@app.route("/api/staff/<int:staff_id>", methods=["PUT"])
@app.route("/api/staff/doctors/<int:staff_id>", methods=["PUT"])
@auth.staff_required("admin")
def api_admin_update_staff(_staff, staff_id):
    existing = db.get_staff_by_id(staff_id)
    if not existing:
        return jsonify({"error": "Staff member not found."}), 404

    data = request.get_json(silent=True) or {}

    # Support quick availability-only toggle or full modal save
    is_toggle_only = set(data.keys()) <= {"available"}
    if is_toggle_only:
        updated = db.update_staff(staff_id, {"available": bool(data.get("available"))})
        return jsonify({"staff": updated})

    username = (data.get("username") if "username" in data else existing["username"] or "").strip()
    name = (data.get("name") if "name" in data else existing["name"] or "").strip()
    phone = (data.get("phone") if "phone" in data else existing["phone"] or "").strip()
    role = (data.get("role") if "role" in data else existing["role"] or "").strip().lower()

    if not username:
        return jsonify({"error": "Username is required."}), 400
    if db.is_username_taken(username, exclude_staff_id=staff_id):
        return jsonify({"error": "Username is already taken by another staff member."}), 409
    if not name:
        return jsonify({"error": "Name is required."}), 400
    if not phone:
        return jsonify({"error": "Phone number is required."}), 400
    if not PHONE_RE.match(phone):
        return jsonify({"error": "Invalid phone number format."}), 400
    if role not in db.VALID_STAFF_ROLES:
        return jsonify({"error": "Invalid role."}), 400
    if existing["role"] == "admin" and role != "admin" and db.count_admins() <= 1:
        return jsonify({"error": "Cannot demote the last remaining admin account."}), 400

    updates = {
        "username": username,
        "name": name,
        "role": role,
        "phone": phone,
        "specialty": data.get("specialty", existing["specialty"]),
        "clinic": data.get("clinic", existing["clinic"]),
    }
    if "available" in data:
        updates["available"] = bool(data.get("available"))
    pw = str(data.get("password") or "").strip()
    if pw:
        updates["password_hash"] = auth.hash_secret(pw)

    updated = db.update_staff(staff_id, updates)
    return jsonify({"staff": updated})


@app.route("/api/staff/<int:staff_id>", methods=["DELETE"])
@app.route("/api/staff/doctors/<int:staff_id>", methods=["DELETE"])
@auth.staff_required("admin")
def api_admin_delete_staff(admin_user, staff_id):
    if admin_user["id"] == staff_id:
        return jsonify({"error": "Cannot delete your own logged-in admin account."}), 400
    existing = db.get_staff_by_id(staff_id)
    if not existing:
        return jsonify({"error": "Staff member not found."}), 404
    if existing["role"] == "admin" and db.count_admins() <= 1:
        return jsonify({"error": "Cannot delete the last remaining admin account."}), 400

    ok = db.delete_staff(staff_id)
    if not ok:
        return jsonify({"error": "Staff member not found."}), 404
    return jsonify({"deleted": True})


@app.route("/api/staff/settings", methods=["PUT"])
@auth.staff_required("admin")
def api_admin_update_settings(_staff):
    data = request.get_json(silent=True) or {}
    pharm_phone = (data.get("pharmacy_phone") or "").strip()
    if "pharmacy_phone" in data:
        if not pharm_phone or not PHONE_RE.match(pharm_phone):
            return jsonify({"error": "Valid hospital pharmacy phone number is required."}), 400
    updated = db.update_settings(data)
    return jsonify({"settings": updated})


def _get_lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run PicRx server")
    parser.add_argument("--http", action="store_true", help="Run over plain HTTP instead of HTTPS")
    args, _unknown = parser.parse_known_args()

    use_http = args.http or os.environ.get("PICRX_HTTP") == "1"
    scheme = "http" if use_http else "https"
    ssl_ctx = None if use_http else "adhoc"
    lan_ip = _get_lan_ip()

    print(f"\n  PicRx running ({scheme.upper()}):")
    print(f"    Local:   {scheme}://localhost:5000")
    print(f"    Network: {scheme}://{lan_ip}:5000\n")

    use_reloader = os.environ.get("FLASK_USE_RELOADER", "1") == "1"
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=use_reloader, ssl_context=ssl_ctx)
