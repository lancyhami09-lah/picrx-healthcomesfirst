"""PERSON 2: Prescription image -> plan JSON (see contract.py).
Runs in MOCK mode (returns samples/sample_plan.json) until GEMINI_API_KEY is set."""
import json, os
from contract import normalize_plan

PROMPT = """You read medical prescriptions. Return ONLY JSON like:
{"medicines":[{"name":str,"dose":str,"times":["morning"|"afternoon"|"night"],
"food":"before"|"after"|"with"|"none"|"unknown","days":int,"uncertain":bool}]}
Map OD=morning, BD=morning+night, TDS=morning+afternoon+night, HS=night.
AC=before food, PC=after food. If ANYTHING is unclear or unreadable, set uncertain=true
and food="unknown". Never guess a dose."""

SAMPLE = os.path.join(os.path.dirname(__file__), "..", "samples", "sample_plan.json")


def read_prescription(image_bytes, mime="image/jpeg"):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        with open(SAMPLE) as f:
            return json.load(f)  # MOCK MODE
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=key)
    resp = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=[types.Part.from_bytes(data=image_bytes, mime_type=mime), PROMPT],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return normalize_plan(json.loads(resp.text))
