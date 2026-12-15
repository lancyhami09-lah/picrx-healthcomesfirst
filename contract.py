"""THE DATA CONTRACT. Everyone's code talks through this shape. Change it only with the whole team.

plan = {"medicines": [ {name, dose, times, food, days, uncertain} ]}
  times : list of "morning" | "afternoon" | "night"
  food  : "before" | "after" | "with" | "none" | "unknown"
  days  : int (0 if unknown)
  uncertain : True if the reader could not be sure (goes to the doctor)
"""
VALID_TIMES = {"morning", "afternoon", "night"}
VALID_FOOD = {"before", "after", "with", "none", "unknown"}


def validate_plan(plan):
    """Return a list of error strings. Empty list = valid."""
    errors = []
    if not isinstance(plan, dict) or not isinstance(plan.get("medicines"), list):
        return ["plan must be {'medicines': [...]}"]
    for i, m in enumerate(plan["medicines"]):
        if not m.get("name"):
            errors.append(f"medicine {i}: missing name")
        if not set(m.get("times", [])) <= VALID_TIMES or not m.get("times"):
            errors.append(f"medicine {i}: times must be a non-empty subset of {sorted(VALID_TIMES)}")
        if m.get("food") not in VALID_FOOD:
            errors.append(f"medicine {i}: food must be one of {sorted(VALID_FOOD)}")
        if not isinstance(m.get("days"), int):
            errors.append(f"medicine {i}: days must be an int")
        if not isinstance(m.get("uncertain"), bool):
            errors.append(f"medicine {i}: uncertain must be true/false")
    return errors


def normalize_plan(plan):
    """Anything unclear becomes uncertain=True so the doctor checks it. Never guess."""
    for m in plan.get("medicines", []):
        m.setdefault("dose", "")
        if m.get("food") not in VALID_FOOD:
            m["food"] = "unknown"
        if m["food"] == "unknown" or not m.get("dose"):
            m["uncertain"] = True
        m.setdefault("uncertain", False)
        m["days"] = m["days"] if isinstance(m.get("days"), int) else 0
    return plan
