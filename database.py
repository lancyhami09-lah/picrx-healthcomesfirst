import json
import os
import sqlite3
from datetime import date, datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "picrx.db")

VALID_FORMS = ("tablet", "capsule", "syrup", "drops", "injection", "ointment", "inhaler")
VALID_FOODS = ("before", "after", "with", "none")
VALID_SLOTS = ("morning", "afternoon", "night")
VALID_LANGUAGES = ("en", "ta", "hi")
VALID_FOLLOW_UPS = ("doctor", "pharmacy", "both", "none")
VALID_STAFF_ROLES = ("admin", "doctor", "pharmacist")

DEFAULT_SETTINGS = {
    "pharmacy_phone": "+919876500111",
    "hospital_name": "PicRx Care Hospital",
}


def get_db_path():
    return os.environ.get("PICRX_DB", DEFAULT_DB_PATH)


def get_db():
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS staff (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                name TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'doctor', 'pharmacist')),
                specialty TEXT NOT NULL DEFAULT '',
                phone TEXT NOT NULL DEFAULT '',
                clinic TEXT NOT NULL DEFAULT '',
                available INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT UNIQUE NOT NULL,
                pin_hash TEXT NOT NULL,
                name TEXT NOT NULL DEFAULT 'Patient',
                language TEXT NOT NULL DEFAULT 'en' CHECK(language IN ('en', 'ta', 'hi')),
                assigned_doctor_id INTEGER REFERENCES staff(id) ON DELETE SET NULL,
                morning_time TEXT NOT NULL DEFAULT '07:00',
                afternoon_time TEXT NOT NULL DEFAULT '12:00',
                night_time TEXT NOT NULL DEFAULT '19:00',
                food_retry_minutes INTEGER NOT NULL DEFAULT 10,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS prescriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
                doctor_id INTEGER REFERENCES staff(id) ON DELETE SET NULL,
                status TEXT NOT NULL DEFAULT 'unclear' CHECK(status IN ('published', 'unclear', 'pending', 'verified')),
                image_path TEXT,
                raw_ocr_text TEXT NOT NULL DEFAULT '',
                ai_note TEXT NOT NULL DEFAULT '',
                verified_by INTEGER REFERENCES staff(id) ON DELETE SET NULL,
                verified_by_name TEXT,
                verified_at TEXT,
                start_date TEXT,
                follow_up TEXT NOT NULL DEFAULT 'both' CHECK(follow_up IN ('doctor', 'pharmacy', 'both', 'none')),
                alert_state TEXT NOT NULL DEFAULT 'active' CHECK(alert_state IN ('active', '3day', '1day', 'finished', 'contacted')),
                alert_dismissed_at TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS tablet_photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
                patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
                image_path TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS medicines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
                name TEXT,
                form TEXT,
                morning REAL,
                afternoon REAL,
                night REAL,
                food TEXT,
                duration_days INTEGER,
                ongoing INTEGER NOT NULL DEFAULT 0,
                tablet_photo_id INTEGER REFERENCES tablet_photos(id) ON DELETE SET NULL,
                original_text TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                uncertain TEXT NOT NULL DEFAULT '[]',
                sort_order INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS intake_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
                prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
                medicine_id INTEGER NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
                slot TEXT NOT NULL CHECK(slot IN ('morning', 'afternoon', 'night')),
                log_date TEXT NOT NULL,
                taken_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                UNIQUE(medicine_id, slot, log_date)
            );

            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
                doctor_id INTEGER REFERENCES staff(id) ON DELETE SET NULL,
                prescription_id INTEGER REFERENCES prescriptions(id) ON DELETE SET NULL,
                visit_date TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                notes TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS access_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
                staff_name TEXT NOT NULL,
                patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
                usual_doctor_id INTEGER REFERENCES staff(id) ON DELETE SET NULL,
                usual_doctor_name TEXT NOT NULL DEFAULT '',
                reason TEXT NOT NULL DEFAULT 'cover_unavailable',
                accessed_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS food_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
                slot TEXT NOT NULL CHECK(slot IN ('morning', 'afternoon', 'night')),
                log_date TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                answered_at TEXT,
                answer TEXT CHECK(answer IN ('yes', 'no', 'missed')),
                next_ask_at TEXT,
                UNIQUE(patient_id, slot, log_date)
            );

            CREATE TABLE IF NOT EXISTS edit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
                staff_name TEXT NOT NULL,
                patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
                prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
                medicine_id INTEGER,
                medicine_name TEXT NOT NULL DEFAULT '',
                changes_summary TEXT NOT NULL,
                edited_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        for key, value in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, value),
            )
        # Safe column migration if upgrading existing DB
        p_cols = {r["name"] for r in conn.execute("PRAGMA table_info(patients)").fetchall()}
        if "food_retry_minutes" not in p_cols:
            conn.execute("ALTER TABLE patients ADD COLUMN food_retry_minutes INTEGER NOT NULL DEFAULT 10")
        conn.commit()


def reset_all_tables():
    """Drop all tables and recreate a clean schema (used by seed.py --reset)."""
    with get_db() as conn:
        conn.executescript(
            """
            PRAGMA foreign_keys = OFF;
            DROP TABLE IF EXISTS edit_log;
            DROP TABLE IF EXISTS food_logs;
            DROP TABLE IF EXISTS access_log;
            DROP TABLE IF EXISTS visits;
            DROP TABLE IF EXISTS intake_logs;
            DROP TABLE IF EXISTS medicines;
            DROP TABLE IF EXISTS tablet_photos;
            DROP TABLE IF EXISTS prescriptions;
            DROP TABLE IF EXISTS patients;
            DROP TABLE IF EXISTS staff;
            DROP TABLE IF EXISTS settings;
            PRAGMA foreign_keys = ON;
            """
        )
        conn.commit()
    init_db()


def _parse_uncertain(raw_val):
    if isinstance(raw_val, list):
        return [str(x) for x in raw_val]
    if not raw_val:
        return []
    try:
        parsed = json.loads(raw_val)
        return [str(x) for x in parsed] if isinstance(parsed, list) else []
    except (TypeError, ValueError):
        return []


def _normalize_float(val):
    if val is None or val == "":
        return None
    if isinstance(val, str):
        s = val.strip().replace("½", "0.5")
        if s == "":
            return None
        if s == "1/2":
            return 0.5
        val = float(s)
    else:
        val = float(val)
    if val < 0:
        raise ValueError("Quantity cannot be negative.")
    return round(val, 2)


def _normalize_int(val):
    if val is None or val == "":
        return None
    n = int(float(val))
    if n < 0:
        raise ValueError("Duration cannot be negative.")
    return n


# ---------------------------
# Settings
# ---------------------------

def get_settings():
    with get_db() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        res = dict(DEFAULT_SETTINGS)
        for r in rows:
            res[r["key"]] = r["value"]
        return res


def update_settings(updates):
    allowed = {"pharmacy_phone", "hospital_name"}
    with get_db() as conn:
        for k, v in updates.items():
            if k in allowed and v is not None:
                conn.execute(
                    "INSERT INTO settings (key, value) VALUES (?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (k, str(v).strip()),
                )
        conn.commit()
    return get_settings()


# ---------------------------
# Staff & Doctors
# ---------------------------

def count_staff():
    with get_db() as conn:
        return conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0]


def count_admins():
    with get_db() as conn:
        return conn.execute("SELECT COUNT(*) FROM staff WHERE role = 'admin'").fetchone()[0]


def is_username_taken(username, exclude_staff_id=None):
    with get_db() as conn:
        if exclude_staff_id is not None:
            row = conn.execute(
                "SELECT 1 FROM staff WHERE username = ? AND id != ?",
                (username.strip(), exclude_staff_id),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT 1 FROM staff WHERE username = ?",
                (username.strip(),),
            ).fetchone()
        return row is not None


def get_staff_by_id(staff_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, username, name, role, specialty, phone, clinic, available, created_at FROM staff WHERE id = ?",
            (staff_id,),
        ).fetchone()
        return dict(row) if row else None


def get_staff_auth_by_username(username):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM staff WHERE username = ?", (username.strip(),)).fetchone()
        return dict(row) if row else None


def list_staff(role=None):
    with get_db() as conn:
        if role in VALID_STAFF_ROLES:
            rows = conn.execute(
                "SELECT id, username, name, role, specialty, phone, clinic, available, created_at "
                "FROM staff WHERE role = ? ORDER BY name COLLATE NOCASE ASC",
                (role,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, username, name, role, specialty, phone, clinic, available, created_at "
                "FROM staff ORDER BY role ASC, name COLLATE NOCASE ASC"
            ).fetchall()
        return [dict(r) for r in rows]


def create_staff(username, password_hash, name, role, specialty="", phone="", clinic="", available=1):
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO staff (username, password_hash, name, role, specialty, phone, clinic, available)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                username.strip(),
                password_hash,
                name.strip(),
                role,
                specialty.strip(),
                phone.strip(),
                clinic.strip(),
                1 if available else 0,
            ),
        )
        conn.commit()
        return get_staff_by_id(cur.lastrowid)


def update_staff(staff_id, updates):
    fields = []
    values = []
    for col in ("username", "name", "role", "specialty", "phone", "clinic"):
        if col in updates and updates[col] is not None:
            fields.append(f"{col} = ?")
            values.append(str(updates[col]).strip())
    if "available" in updates and updates["available"] is not None:
        fields.append("available = ?")
        values.append(1 if updates["available"] else 0)
    if "password_hash" in updates and updates["password_hash"]:
        fields.append("password_hash = ?")
        values.append(updates["password_hash"])

    if not fields:
        return get_staff_by_id(staff_id)

    values.append(staff_id)
    with get_db() as conn:
        conn.execute(f"UPDATE staff SET {', '.join(fields)} WHERE id = ?", values)
        conn.commit()
    return get_staff_by_id(staff_id)


def delete_staff(staff_id):
    with get_db() as conn:
        conn.execute("UPDATE patients SET assigned_doctor_id = NULL WHERE assigned_doctor_id = ?", (staff_id,))
        conn.execute("UPDATE prescriptions SET doctor_id = NULL WHERE doctor_id = ?", (staff_id,))
        conn.execute("UPDATE prescriptions SET verified_by = NULL WHERE verified_by = ?", (staff_id,))
        conn.execute("UPDATE visits SET doctor_id = NULL WHERE doctor_id = ?", (staff_id,))
        conn.execute("UPDATE access_log SET usual_doctor_id = NULL WHERE usual_doctor_id = ?", (staff_id,))
        cur = conn.execute("DELETE FROM staff WHERE id = ?", (staff_id,))
        conn.commit()
        return cur.rowcount > 0


# ---------------------------
# Patients
# ---------------------------

def normalize_phone(phone):
    return "".join(ch for ch in str(phone or "") if ch.isdigit() or ch == "+").strip()


def get_patient_by_id(patient_id):
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT p.id, p.phone, p.name, p.language, p.assigned_doctor_id,
                   p.morning_time, p.afternoon_time, p.night_time, p.food_retry_minutes, p.created_at,
                   s.name AS doctor_name, s.phone AS doctor_phone,
                   s.specialty AS doctor_specialty, s.clinic AS doctor_clinic,
                   s.available AS doctor_available
            FROM patients p
            LEFT JOIN staff s ON p.assigned_doctor_id = s.id
            WHERE p.id = ?
            """,
            (patient_id,),
        ).fetchone()
        return dict(row) if row else None


def get_patient_auth_by_phone(phone):
    norm = normalize_phone(phone)
    with get_db() as conn:
        row = conn.execute("SELECT * FROM patients WHERE phone = ?", (norm,)).fetchone()
        return dict(row) if row else None


def create_patient(phone, pin_hash, name="Patient", language="en", assigned_doctor_id=None):
    norm = normalize_phone(phone)
    lang = language if language in VALID_LANGUAGES else "en"
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO patients (phone, pin_hash, name, language, assigned_doctor_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (norm, pin_hash, (name or "Patient").strip() or "Patient", lang, assigned_doctor_id),
        )
        conn.commit()
        return get_patient_by_id(cur.lastrowid)


def update_patient(patient_id, updates):
    fields = []
    values = []
    if "name" in updates and updates["name"] is not None:
        fields.append("name = ?")
        values.append(str(updates["name"]).strip() or "Patient")
    if "language" in updates and updates["language"] in VALID_LANGUAGES:
        fields.append("language = ?")
        values.append(updates["language"])
    if "assigned_doctor_id" in updates:
        fields.append("assigned_doctor_id = ?")
        doc_val = updates["assigned_doctor_id"]
        values.append(int(doc_val) if str(doc_val or "").isdigit() else None)
    for tcol in ("morning_time", "afternoon_time", "night_time"):
        if tcol in updates and updates[tcol]:
            fields.append(f"{tcol} = ?")
            values.append(str(updates[tcol]).strip())
    if "food_retry_minutes" in updates and updates["food_retry_minutes"] is not None:
        try:
            rm = int(updates["food_retry_minutes"])
            if 1 <= rm <= 60:
                fields.append("food_retry_minutes = ?")
                values.append(rm)
        except (TypeError, ValueError):
            pass

    if not fields:
        return get_patient_by_id(patient_id)

    values.append(patient_id)
    with get_db() as conn:
        conn.execute(f"UPDATE patients SET {', '.join(fields)} WHERE id = ?", values)
        conn.commit()
    return get_patient_by_id(patient_id)


def search_patients(query=""):
    q = (query or "").strip()
    with get_db() as conn:
        base_sql = """
            SELECT p.id, p.phone, p.name, p.language, p.assigned_doctor_id,
                   p.morning_time, p.afternoon_time, p.night_time, p.created_at,
                   s.name AS doctor_name, s.available AS doctor_available
            FROM patients p
            LEFT JOIN staff s ON p.assigned_doctor_id = s.id
        """
        if not q:
            rows = conn.execute(base_sql + " ORDER BY p.id DESC").fetchall()
        elif q.isdigit():
            like_q = f"%{q}%"
            rows = conn.execute(
                base_sql + " WHERE p.id = ? OR p.phone LIKE ? OR p.name LIKE ? ORDER BY p.id DESC",
                (int(q), like_q, like_q),
            ).fetchall()
        else:
            like_q = f"%{q}%"
            rows = conn.execute(
                base_sql + " WHERE p.phone LIKE ? OR p.name LIKE ? ORDER BY p.id DESC",
                (like_q, like_q),
            ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------
# Prescriptions, Tablet Photos & Medicines
# ---------------------------

def _hydrate_prescription(conn, row):
    rx = dict(row)
    patient = conn.execute(
        """
        SELECT p.id, p.phone, p.name, p.language, p.assigned_doctor_id,
               p.morning_time, p.afternoon_time, p.night_time,
               s.name AS assigned_doctor_name, s.phone AS assigned_doctor_phone,
               s.available AS assigned_doctor_available
        FROM patients p
        LEFT JOIN staff s ON p.assigned_doctor_id = s.id
        WHERE p.id = ?
        """,
        (rx["patient_id"],),
    ).fetchone()
    rx["patient"] = dict(patient) if patient else None

    if rx.get("doctor_id"):
        doc = conn.execute(
            "SELECT id, name, specialty, phone, clinic, available FROM staff WHERE id = ?",
            (rx["doctor_id"],),
        ).fetchone()
        rx["doctor"] = dict(doc) if doc else None
    else:
        rx["doctor"] = None

    photos = conn.execute(
        "SELECT * FROM tablet_photos WHERE prescription_id = ? ORDER BY id ASC",
        (rx["id"],),
    ).fetchall()
    photo_map = {p["id"]: dict(p) for p in photos}
    rx["tablet_photos"] = list(photo_map.values())

    meds_rows = conn.execute(
        "SELECT * FROM medicines WHERE prescription_id = ? ORDER BY sort_order ASC, id ASC",
        (rx["id"],),
    ).fetchall()
    meds = []
    for m in meds_rows:
        md = dict(m)
        md["uncertain"] = _parse_uncertain(md.get("uncertain"))
        md["ongoing"] = bool(md.get("ongoing"))
        tp = photo_map.get(md.get("tablet_photo_id"))
        md["tablet_photo_path"] = tp["image_path"] if tp else None
        meds.append(md)
    rx["medicines"] = meds
    return rx


def _insert_medicines(conn, rx_id, medicines):
    for idx, med in enumerate(medicines or []):
        name = (med.get("name") or "").strip() or None
        form_raw = (med.get("form") or "").strip().lower()
        form = form_raw if form_raw in VALID_FORMS else None

        morning = _normalize_float(med.get("morning"))
        afternoon = _normalize_float(med.get("afternoon"))
        night = _normalize_float(med.get("night"))

        food_raw = (med.get("food") or "").strip().lower()
        food = food_raw if food_raw in VALID_FOODS else None

        ongoing = 1 if med.get("ongoing") else 0
        duration_days = None if ongoing else _normalize_int(med.get("duration_days"))
        tp_id = med.get("tablet_photo_id")
        tablet_photo_id = int(tp_id) if str(tp_id or "").isdigit() else None

        original_text = (med.get("original_text") or "").strip()
        notes = (med.get("notes") or "").strip()
        uncertain = _parse_uncertain(med.get("uncertain"))

        conn.execute(
            """
            INSERT INTO medicines (
                prescription_id, name, form, morning, afternoon, night,
                food, duration_days, ongoing, tablet_photo_id,
                original_text, notes, uncertain, sort_order
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rx_id,
                name,
                form,
                morning,
                afternoon,
                night,
                food,
                duration_days,
                ongoing,
                tablet_photo_id,
                original_text,
                notes,
                json.dumps(uncertain),
                idx,
            ),
        )


def create_prescription(
    patient_id,
    doctor_id=None,
    image_path=None,
    raw_ocr_text="",
    ai_note="",
    medicines=None,
    status="unclear",
    start_date=None,
    follow_up="both",
):
    st = status if status in ("published", "unclear") else "unclear"
    fu = follow_up if follow_up in VALID_FOLLOW_UPS else "both"
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO prescriptions (
                patient_id, doctor_id, status, image_path, raw_ocr_text, ai_note, start_date, follow_up
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_id,
                doctor_id if doctor_id else None,
                st,
                image_path,
                raw_ocr_text or "",
                ai_note or "",
                start_date,
                fu,
            ),
        )
        rx_id = cur.lastrowid
        _insert_medicines(conn, rx_id, medicines or [])
        if st == "published":
            conn.execute(
                "INSERT INTO visits (patient_id, doctor_id, prescription_id, notes) VALUES (?, ?, ?, ?)",
                (patient_id, doctor_id if doctor_id else None, rx_id, "Auto-published prescription"),
            )
        conn.commit()
    return get_prescription(rx_id)


def add_tablet_photo(prescription_id, patient_id, image_path):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO tablet_photos (prescription_id, patient_id, image_path) VALUES (?, ?, ?)",
            (prescription_id, patient_id, image_path),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tablet_photos WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row) if row else None


def get_prescription(rx_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM prescriptions WHERE id = ?", (rx_id,)).fetchone()
        if not row:
            return None
        return _hydrate_prescription(conn, row)


def list_prescriptions(status=None, patient_id=None, limit=None):
    with get_db() as conn:
        clauses = []
        params = []
        if status in ("published", "unclear", "pending", "verified"):
            clauses.append("status = ?")
            params.append(status)
        if patient_id is not None:
            clauses.append("patient_id = ?")
            params.append(patient_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        lim_sql = f" LIMIT {int(limit)}" if limit else ""
        rows = conn.execute(
            f"SELECT * FROM prescriptions {where} ORDER BY updated_at DESC, id DESC{lim_sql}",
            params,
        ).fetchall()
        return [_hydrate_prescription(conn, r) for r in rows]


def is_prescription_complete_and_valid(rx):
    meds = rx.get("medicines") or []
    if not meds:
        return False, "At least one medicine is required."
    for idx, med in enumerate(meds):
        label = med.get("name") or f"Medicine #{idx + 1}"
        if not (med.get("name") or "").strip():
            return False, f"Medicine #{idx + 1}: Name is required."
        if (med.get("form") or "").strip().lower() not in VALID_FORMS:
            return False, f"{label}: Form is required."
        slot_vals = []
        for slot in VALID_SLOTS:
            v = med.get(slot)
            if v is None:
                return False, f"{label}: {slot.capitalize()} quantity is required (0 allowed)."
            try:
                f = float(v)
                if f < 0:
                    return False, f"{label}: {slot.capitalize()} quantity cannot be negative."
                slot_vals.append(f)
            except (TypeError, ValueError):
                return False, f"{label}: {slot.capitalize()} must be numeric."
        if sum(slot_vals) <= 0:
            return False, f"{label}: At least one slot must be above 0."
        if not med.get("ongoing"):
            dur = med.get("duration_days")
            if dur is None or int(dur) < 1:
                return False, f"{label}: Duration in days (>= 1) or Ongoing is required."
    return True, None


def get_medicine_by_id(med_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM medicines WHERE id = ?", (med_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["uncertain"] = _parse_uncertain(d.get("uncertain"))
        d["ongoing"] = bool(d.get("ongoing"))
        return d


def update_medicine_with_audit(med_id, staff_id, staff_name, updates):
    """Edit a single medicine row from staff patient record, record edit_log, and auto-publish if complete."""
    with get_db() as conn:
        old = conn.execute("SELECT * FROM medicines WHERE id = ?", (med_id,)).fetchone()
        if not old:
            return None, "Medicine not found."
        rx = conn.execute("SELECT * FROM prescriptions WHERE id = ?", (old["prescription_id"],)).fetchone()
        if not rx:
            return None, "Prescription not found."

        new_name = (updates.get("name") or "").strip() or None
        form_raw = (updates.get("form") or "").strip().lower()
        new_form = form_raw if form_raw in VALID_FORMS else None
        new_m = _normalize_float(updates.get("morning"))
        new_a = _normalize_float(updates.get("afternoon"))
        new_n = _normalize_float(updates.get("night"))
        food_raw = (updates.get("food") or "").strip().lower()
        new_food = food_raw if food_raw in VALID_FOODS else None
        new_ongoing = 1 if updates.get("ongoing") else 0
        new_dur = None if new_ongoing else _normalize_int(updates.get("duration_days"))
        new_notes = (updates.get("notes") or "").strip()
        tp_raw = updates.get("tablet_photo_id")
        new_tp = int(tp_raw) if str(tp_raw or "").isdigit() else None

        # Validate complete medicine before saving
        if not new_name:
            return None, "Medicine name is required."
        if not new_form:
            return None, "Medicine form is required."
        if new_m is None or new_a is None or new_n is None or (new_m + new_a + new_n) <= 0:
            return None, "All three slot quantities (0 allowed) with at least one > 0 are required."
        if not new_ongoing and (new_dur is None or new_dur < 1):
            return None, "Duration in days (>= 1) or Ongoing is required."

        # Build human-readable field diff for edit_log
        diffs = []
        comparisons = [
            ("name", old["name"], new_name),
            ("form", old["form"], new_form),
            ("morning", old["morning"], new_m),
            ("afternoon", old["afternoon"], new_a),
            ("night", old["night"], new_n),
            ("food", old["food"], new_food),
            ("duration_days", old["duration_days"], new_dur),
            ("ongoing", bool(old["ongoing"]), bool(new_ongoing)),
            ("notes", old["notes"], new_notes),
        ]
        for label, o_val, n_val in comparisons:
            if o_val != n_val:
                diffs.append(f"{label}: {o_val} -> {n_val}")
        summary = "; ".join(diffs) if diffs else "Saved without field changes"

        conn.execute(
            """
            UPDATE medicines
            SET name = ?, form = ?, morning = ?, afternoon = ?, night = ?,
                food = ?, duration_days = ?, ongoing = ?, notes = ?,
                tablet_photo_id = ?, uncertain = '[]'
            WHERE id = ?
            """,
            (new_name, new_form, new_m, new_a, new_n, new_food, new_dur, new_ongoing, new_notes, new_tp, med_id),
        )

        conn.execute(
            """
            INSERT INTO edit_log (staff_id, staff_name, patient_id, prescription_id, medicine_id, medicine_name, changes_summary)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (staff_id, staff_name, rx["patient_id"], rx["id"], med_id, new_name, summary),
        )
        conn.commit()

    # Check if full prescription is now complete & valid -> auto-publish if unclear
    hydrated = get_prescription(rx["id"])
    valid, _err = is_prescription_complete_and_valid(hydrated)
    if valid and hydrated["status"] != "published":
        today_str = date.today().isoformat()
        with get_db() as conn:
            conn.execute(
                """
                UPDATE prescriptions
                SET status = 'published',
                    start_date = COALESCE(start_date, ?),
                    follow_up = CASE WHEN follow_up = 'none' THEN 'both' ELSE follow_up END,
                    updated_at = datetime('now', 'localtime')
                WHERE id = ?
                """,
                (today_str, rx["id"]),
            )
            has_visit = conn.execute("SELECT 1 FROM visits WHERE prescription_id = ?", (rx["id"],)).fetchone()
            if not has_visit:
                conn.execute(
                    "INSERT INTO visits (patient_id, doctor_id, prescription_id, notes) VALUES (?, ?, ?, ?)",
                    (rx["patient_id"], rx["doctor_id"], rx["id"], f"Completed by {staff_name}"),
                )
            conn.commit()
        hydrated = get_prescription(rx["id"])
    else:
        with get_db() as conn:
            conn.execute(
                "UPDATE prescriptions SET updated_at = datetime('now', 'localtime') WHERE id = ?",
                (rx["id"],),
            )
            conn.commit()
        hydrated = get_prescription(rx["id"])

    return hydrated, None


def publish_prescription_direct(rx_id, start_date=None, follow_up="both", doctor_id=None):
    sd = start_date or date.today().isoformat()
    fu = follow_up if follow_up in VALID_FOLLOW_UPS else "both"
    with get_db() as conn:
        rx_row = conn.execute("SELECT * FROM prescriptions WHERE id = ?", (rx_id,)).fetchone()
        if not rx_row:
            return None
        doc_val = doctor_id if doctor_id else rx_row["doctor_id"]
        conn.execute(
            """
            UPDATE prescriptions
            SET status = 'published',
                doctor_id = ?,
                start_date = ?,
                follow_up = ?,
                alert_state = 'active',
                alert_dismissed_at = NULL,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (doc_val, sd, fu, rx_id),
        )
        if doc_val:
            conn.execute(
                "UPDATE patients SET assigned_doctor_id = COALESCE(assigned_doctor_id, ?) WHERE id = ?",
                (doc_val, rx_row["patient_id"]),
            )
        has_visit = conn.execute("SELECT 1 FROM visits WHERE prescription_id = ?", (rx_id,)).fetchone()
        if not has_visit:
            conn.execute(
                "INSERT INTO visits (patient_id, doctor_id, prescription_id, notes) VALUES (?, ?, ?, ?)",
                (rx_row["patient_id"], doc_val, rx_id, "Published prescription"),
            )
        conn.commit()
    return get_prescription(rx_id)


def update_prescription_medicines_seed(rx_id, doctor_id=None, follow_up=None, medicines=None):
    """Helper used by seed.py to populate prescription medicines cleanly."""
    with get_db() as conn:
        if doctor_id is not None or follow_up is not None:
            conn.execute(
                "UPDATE prescriptions SET doctor_id = COALESCE(?, doctor_id), follow_up = COALESCE(?, follow_up) WHERE id = ?",
                (doctor_id, follow_up, rx_id),
            )
        if medicines is not None:
            conn.execute("DELETE FROM medicines WHERE prescription_id = ?", (rx_id,))
            _insert_medicines(conn, rx_id, medicines)
        conn.commit()
    return get_prescription(rx_id)


def mark_prescription_contacted(rx_id):
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE prescriptions SET alert_state = 'contacted', alert_dismissed_at = date('now', 'localtime'), updated_at = datetime('now', 'localtime') WHERE id = ?",
            (rx_id,),
        )
        conn.commit()
        return cur.rowcount > 0


def dismiss_prescription_alert(rx_id, tier, dismissed_date=None):
    if tier not in ("3day", "1day", "finished"):
        return False
    d_str = dismissed_date or date.today().isoformat()
    with get_db() as conn:
        cur = conn.execute(
            """
            UPDATE prescriptions
            SET alert_state = ?,
                alert_dismissed_at = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ? AND alert_state != 'contacted'
            """,
            (tier, d_str, rx_id),
        )
        conn.commit()
        return cur.rowcount > 0


# ---------------------------
# Course Calculations & Alerts
# ---------------------------

def compute_medicine_course(med, start_date_str, today_date=None):
    today_d = today_date or date.today()
    if med.get("ongoing"):
        return {
            "ongoing": True,
            "start_date": start_date_str,
            "end_date": None,
            "days_remaining": None,
            "is_finished": False,
            "is_ending_soon": False,
            "alert_tier": None,
        }

    dur = med.get("duration_days")
    if not start_date_str or not dur:
        return {
            "ongoing": False,
            "start_date": start_date_str,
            "end_date": None,
            "days_remaining": dur,
            "is_finished": False,
            "is_ending_soon": False,
            "alert_tier": None,
        }

    start_d = date.fromisoformat(start_date_str[:10])
    elapsed = (today_d - start_d).days
    remaining = dur - elapsed
    end_d = start_d + timedelta(days=dur - 1)
    is_finished = remaining <= 0
    is_ending_soon = (not is_finished) and remaining <= 3
    if is_finished:
        tier = "finished"
    elif remaining == 1:
        tier = "1day"
    elif remaining <= 3:
        tier = "3day"
    else:
        tier = None
    return {
        "ongoing": False,
        "start_date": start_d.isoformat(),
        "end_date": end_d.isoformat(),
        "days_remaining": max(remaining, 0),
        "is_finished": is_finished,
        "is_ending_soon": is_ending_soon,
        "alert_tier": tier,
    }


# ---------------------------
# Intake Logs, Visits & Access Log
# ---------------------------

def log_intake(patient_id, prescription_id, medicine_id, slot, log_date):
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO intake_logs (patient_id, prescription_id, medicine_id, slot, log_date, taken_at)
            VALUES (?, ?, ?, ?, ?, datetime('now', 'localtime'))
            ON CONFLICT(medicine_id, slot, log_date) DO UPDATE SET
                taken_at = datetime('now', 'localtime')
            """,
            (patient_id, prescription_id, medicine_id, slot, log_date),
        )
        conn.commit()


def undo_intake(medicine_id, slot, log_date):
    with get_db() as conn:
        cur = conn.execute(
            "DELETE FROM intake_logs WHERE medicine_id = ? AND slot = ? AND log_date = ?",
            (medicine_id, slot, log_date),
        )
        conn.commit()
        return cur.rowcount > 0


def get_intake_logs_between(start_date, end_date, patient_id=None):
    with get_db() as conn:
        if patient_id is not None:
            rows = conn.execute(
                "SELECT * FROM intake_logs WHERE log_date >= ? AND log_date <= ? AND patient_id = ?",
                (start_date, end_date, patient_id),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM intake_logs WHERE log_date >= ? AND log_date <= ?",
                (start_date, end_date),
            ).fetchall()
        return [dict(r) for r in rows]


def list_patient_visits(patient_id):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT v.*, s.name AS doctor_name
            FROM visits v
            LEFT JOIN staff s ON v.doctor_id = s.id
            WHERE v.patient_id = ?
            ORDER BY v.visit_date DESC, v.id DESC
            """,
            (patient_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def log_cross_doctor_access(staff_id, staff_name, patient_id, usual_doctor_id, usual_doctor_name):
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO access_log (staff_id, staff_name, patient_id, usual_doctor_id, usual_doctor_name, reason)
            VALUES (?, ?, ?, ?, ?, 'cover_unavailable')
            """,
            (staff_id, staff_name, patient_id, usual_doctor_id, usual_doctor_name or ""),
        )
        conn.commit()


def list_access_logs(limit=100):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT a.*, p.name AS patient_name, p.phone AS patient_phone
            FROM access_log a
            JOIN patients p ON a.patient_id = p.id
            ORDER BY a.accessed_at DESC, a.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------
# Food Check Logs
# ---------------------------

def get_food_log(patient_id, slot, log_date):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM food_logs WHERE patient_id = ? AND slot = ? AND log_date = ?",
            (patient_id, slot, log_date),
        ).fetchone()
        return dict(row) if row else None


def get_food_logs_for_date(patient_id, log_date):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM food_logs WHERE patient_id = ? AND log_date = ?",
            (patient_id, log_date),
        ).fetchall()
        return {r["slot"]: dict(r) for r in rows}


def upsert_food_log(patient_id, slot, log_date, attempts, answered_at, answer, next_ask_at):
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO food_logs (patient_id, slot, log_date, attempts, answered_at, answer, next_ask_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(patient_id, slot, log_date) DO UPDATE SET
                attempts = excluded.attempts,
                answered_at = excluded.answered_at,
                answer = excluded.answer,
                next_ask_at = excluded.next_ask_at
            """,
            (patient_id, slot, log_date, attempts, answered_at, answer, next_ask_at),
        )
        conn.commit()
    return get_food_log(patient_id, slot, log_date)


def list_food_logs_for_patient(patient_id, limit=40):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT * FROM food_logs
            WHERE patient_id = ?
            ORDER BY log_date DESC,
                     CASE slot WHEN 'night' THEN 3 WHEN 'afternoon' THEN 2 ELSE 1 END DESC
            LIMIT ?
            """,
            (patient_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def list_edit_logs_for_patient(patient_id, limit=50):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT * FROM edit_log
            WHERE patient_id = ?
            ORDER BY edited_at DESC, id DESC
            LIMIT ?
            """,
            (patient_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
