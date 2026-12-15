import json, os, sys
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reminders.rules import build_reminders
from contract import validate_plan

NOW = datetime(2026, 12, 15, 9, 0)


def plan(food, unc=False):
    return {"medicines": [{"name": "X", "dose": "1", "times": ["morning"], "food": food, "days": 3, "uncertain": unc}]}


def act(food, status, unc=False):
    return build_reminders(plan(food, unc), {"morning": status} if status else {}, NOW)[0]["action"]


def test_skipped_meal_asks_doctor():
    assert act("after", "skipped") == "ask_doctor"
    assert act("before", "skipped") == "ask_doctor"


def test_after_food_waits_until_eaten():
    assert act("after", None) == "wait_for_meal"
    assert act("after", "later") == "wait_for_meal"
    assert act("after", "eaten") == "remind_at"


def test_before_food_not_after_eating():
    assert act("before", None) == "remind_at"
    assert act("before", "eaten") == "ask_doctor"


def test_uncertain_never_decided():
    assert act("after", "eaten", unc=True) == "ask_doctor"
    assert act("unknown", None) == "ask_doctor"


def test_sample_plan_is_valid():
    p = json.load(open(os.path.join(os.path.dirname(__file__), "..", "samples", "sample_plan.json")))
    assert validate_plan(p) == []
