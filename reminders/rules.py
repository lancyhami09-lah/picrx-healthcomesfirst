"""PERSON 5: food-aware reminder rules. Pure functions, easy to test.
Safety rule: when unsure or a meal is skipped, DO NOT decide -> ask_doctor."""
from datetime import datetime, timedelta

MEAL_TIMES = {"morning": "08:00", "afternoon": "13:00", "night": "20:00"}  # fixed for the demo
OFFSET = timedelta(minutes=30)


def _meal_dt(slot, now):
    h, m = map(int, MEAL_TIMES[slot].split(":"))
    return now.replace(hour=h, minute=m, second=0, microsecond=0)


def build_reminders(plan, meal_status, now=None):
    """meal_status: {"morning": "eaten"|"later"|"skipped"} (missing = not asked yet).
    Returns a list of {medicine, slot, action, at}; action = remind_at | wait_for_meal | ask_doctor."""
    now = now or datetime.now()
    out = []
    for m in plan["medicines"]:
        for slot in m["times"]:
            status = meal_status.get(slot)
            meal = _meal_dt(slot, now)
            item = {"medicine": m["name"], "slot": slot, "action": "", "at": None}
            if m.get("uncertain") or m["food"] == "unknown":
                item["action"] = "ask_doctor"
            elif m["food"] == "none":
                item.update(action="remind_at", at=meal)
            elif status == "skipped":
                item["action"] = "ask_doctor"
            elif status == "later":
                item["action"] = "wait_for_meal"
            elif m["food"] == "before":
                if status == "eaten":
                    item["action"] = "ask_doctor"      # already ate: a before-food dose is no longer clear
                else:
                    item.update(action="remind_at", at=meal - OFFSET)
            elif m["food"] == "after":
                if status == "eaten":
                    item.update(action="remind_at", at=now + OFFSET)
                else:
                    item["action"] = "wait_for_meal"
            elif m["food"] == "with":
                item.update(action="remind_at", at=now if status == "eaten" else meal)
            out.append(item)
    return out
