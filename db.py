"""PERSON 1: tiny SQLite layer. JSON blobs keep it simple for 8 hours."""
import json, sqlite3, os

PATH = os.path.join(os.path.dirname(__file__), "picrx.db")


def conn():
    c = sqlite3.connect(PATH)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY, plan TEXT, meals TEXT DEFAULT '{}');
    CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, plan_id INTEGER, med_index INTEGER, status TEXT DEFAULT 'pending');
    """)
    return c


def save_plan(plan):
    with conn() as c:
        pid = c.execute("INSERT INTO plans(plan) VALUES(?)", (json.dumps(plan),)).lastrowid
        for i, m in enumerate(plan["medicines"]):
            if m["uncertain"]:
                c.execute("INSERT INTO requests(plan_id,med_index) VALUES(?,?)", (pid, i))
    return pid


def get_plan(pid):
    with conn() as c:
        r = c.execute("SELECT * FROM plans WHERE id=?", (pid,)).fetchone()
    return (json.loads(r["plan"]), json.loads(r["meals"])) if r else (None, None)


def set_meal(pid, slot, status):
    plan, meals = get_plan(pid)
    meals[slot] = status
    with conn() as c:
        c.execute("UPDATE plans SET meals=? WHERE id=?", (json.dumps(meals), pid))
    return plan, meals


def pending_requests():
    with conn() as c:
        rows = c.execute("SELECT * FROM requests WHERE status='pending'").fetchall()
    out = []
    for r in rows:
        plan, _ = get_plan(r["plan_id"])
        out.append({"id": r["id"], "plan_id": r["plan_id"], "med_index": r["med_index"], "medicine": plan["medicines"][r["med_index"]]})
    return out


def approve(request_id, fixed):
    with conn() as c:
        r = c.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
        plan, _ = get_plan(r["plan_id"])
        m = plan["medicines"][r["med_index"]]
        m.update({k: v for k, v in fixed.items() if k in ("name", "dose", "times", "food", "days")})
        m["uncertain"] = False
        c.execute("UPDATE plans SET plan=? WHERE id=?", (json.dumps(plan), r["plan_id"]))
        c.execute("UPDATE requests SET status='approved' WHERE id=?", (request_id,))
