"""PERSON 5: text -> mp3 with ElevenLabs. Returns None in MOCK mode (no key)."""
import os, requests


def speak(text, lang="en"):
    key, voice = os.getenv("ELEVEN_API_KEY"), os.getenv("ELEVEN_VOICE_ID")
    if not key or not voice:
        return None
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
        headers={"xi-api-key": key, "Content-Type": "application/json"},
        json={"text": text, "model_id": os.getenv("ELEVEN_MODEL", "eleven_flash_v2_5")},
        timeout=30)
    r.raise_for_status()
    return r.content
