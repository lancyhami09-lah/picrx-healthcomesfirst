"""PERSON 5: fixed, approved voice scripts (the voice never invents advice).
Tamil lines: ask a Tamil speaker on the team to check them before the demo."""
SLOT = {"en": {"morning": "in the morning", "afternoon": "at noon", "night": "at night"},
        "ta": {"morning": "காலை", "afternoon": "மதியம்", "night": "இரவு"}}
FOOD = {"en": {"before": "before food", "after": "after food", "with": "with food", "none": "", "unknown": ""},
        "ta": {"before": "உணவுக்கு முன்", "after": "உணவுக்குப் பிறகு", "with": "உணவுடன்", "none": "", "unknown": ""}}


def medicine_script(m, lang="en"):
    if m.get("uncertain"):
        return {"en": f"{m['name']}: please ask your doctor.", "ta": f"{m['name']}: மருத்துவரிடம் கேளுங்கள்."}[lang]
    slots = ", ".join(SLOT[lang][t] for t in m["times"])
    food = FOOD[lang][m["food"]]
    if lang == "ta":
        return f"{m['name']}. {slots} {food} எடுத்துக்கொள்ளுங்கள். {m['days']} நாட்களுக்கு."
    return f"{m['name']}. Take it {slots} {food}, for {m['days']} days."


MEAL_QUESTION = {"en": "Have you eaten?", "ta": "நீங்கள் சாப்பிட்டீர்களா?"}
