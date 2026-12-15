import argparse
import os
from datetime import date, datetime, timedelta

from PIL import Image, ImageDraw, ImageFont

from auth import hash_secret
import database as db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_ROOT = os.path.join(BASE_DIR, "uploads")
RX_DIR = os.path.join(UPLOAD_ROOT, "prescriptions")
TAB_DIR = os.path.join(UPLOAD_ROOT, "tablets")


def _load_font(size=18):
    for candidate in ("arial.ttf", "DejaVuSans.ttf", "C:\\Windows\\Fonts\\arial.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _generate_rx_image(filename, doctor_name, clinic_name, patient_name, rx_date, lines):
    os.makedirs(RX_DIR, exist_ok=True)
    full_path = os.path.join(RX_DIR, filename)
    img = Image.new("RGB", (680, 520), color=(252, 253, 255))
    draw = ImageDraw.Draw(img)

    title_font = _load_font(24)
    body_font = _load_font(19)
    small_font = _load_font(15)

    # Header band (mauve)
    draw.rectangle([(0, 0), (680, 96)], fill=(142, 107, 136))
    draw.text((24, 18), clinic_name, fill=(255, 255, 255), font=title_font)
    draw.text((24, 54), f"{doctor_name}", fill=(243, 221, 226), font=body_font)

    # Patient & date info
    draw.text((24, 118), f"Patient: {patient_name}", fill=(74, 53, 72), font=body_font)
    draw.text((460, 118), f"Date: {rx_date}", fill=(138, 117, 134), font=small_font)
    draw.line([(24, 152), (656, 152)], fill=(232, 213, 219), width=2)

    # Rx symbol and medicine lines
    draw.text((24, 168), "Rx", fill=(176, 139, 168), font=title_font)
    y = 212
    for line in lines:
        draw.text((40, y), f"- {line}", fill=(15, 23, 42), font=body_font)
        y += 48

    draw.line([(24, 452), (656, 452)], fill=(203, 213, 225), width=1)
    draw.text((24, 468), f"Signed: {doctor_name}", fill=(71, 85, 105), font=small_font)
    img.save(full_path, format="PNG")
    return f"prescriptions/{filename}"


def _generate_tablet_image(filename, kind="round_white", accent=(2, 132, 199)):
    os.makedirs(TAB_DIR, exist_ok=True)
    full_path = os.path.join(TAB_DIR, filename)
    img = Image.new("RGB", (260, 260), color=(241, 245, 249))
    draw = ImageDraw.Draw(img)

    # Soft circular tray shadow
    draw.ellipse([(22, 22), (238, 238)], fill=(255, 255, 255), outline=(203, 213, 225), width=4)

    if kind == "round_white":
        draw.ellipse([(60, 60), (200, 200)], fill=(255, 255, 255), outline=accent, width=6)
        draw.line([(72, 130), (188, 130)], fill=accent, width=5)
    elif kind == "capsule":
        draw.rounded_rectangle([(50, 92), (210, 168)], radius=38, fill=(253, 224, 71), outline=(15, 23, 42), width=4)
        draw.pieslice([(134, 92), (210, 168)], start=-90, end=90, fill=accent, outline=(15, 23, 42), width=4)
        draw.rectangle([(130, 94), (174, 166)], fill=accent)
        draw.line([(130, 92), (130, 168)], fill=(15, 23, 42), width=4)
    elif kind == "oval_pink":
        draw.rounded_rectangle([(56, 88), (204, 172)], radius=42, fill=(251, 207, 232), outline=(190, 24, 93), width=5)
        draw.line([(130, 92), (130, 168)], fill=(190, 24, 93), width=4)
    elif kind == "syrup_bottle":
        draw.rectangle([(104, 48), (156, 76)], fill=(2, 132, 199))
        draw.rounded_rectangle([(80, 76), (180, 210)], radius=16, fill=(254, 243, 199), outline=(15, 23, 42), width=4)
        draw.rectangle([(84, 126), (176, 186)], fill=(245, 158, 11))
    else:
        draw.ellipse([(64, 64), (196, 196)], fill=(219, 234, 254), outline=accent, width=6)

    img.save(full_path, format="PNG")
    return f"tablets/{filename}"


def _clean_seed_images():
    for folder in (RX_DIR, TAB_DIR):
        if os.path.isdir(folder):
            for fname in os.listdir(folder):
                if fname.startswith("seed_"):
                    try:
                        os.remove(os.path.join(folder, fname))
                    except OSError:
                        pass


def _backdate_prescription_and_visit(rx_id, pub_date_str, _unused_id, _unused_name, doctor_id, visit_notes):
    with db.get_db() as conn:
        conn.execute(
            """
            UPDATE prescriptions
            SET status = 'published',
                start_date = ?,
                created_at = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                pub_date_str,
                f"{pub_date_str} 09:45:00",
                f"{pub_date_str} 10:00:00",
                rx_id,
            ),
        )
        conn.execute(
            "INSERT INTO visits (patient_id, doctor_id, prescription_id, visit_date, notes) "
            "SELECT patient_id, ?, id, ?, ? FROM prescriptions WHERE id = ?",
            (doctor_id, f"{pub_date_str} 09:30:00", visit_notes, rx_id),
        )
        conn.commit()


def _seed_intake_history(patient_id, rx, days_back_list, slots_fn):
    for d_str in days_back_list:
        for med in rx["medicines"]:
            for slot in slots_fn(med, d_str):
                if med.get(slot) and float(med[slot]) > 0:
                    db.log_intake(patient_id, rx["id"], med["id"], slot, d_str)


def run_seed():
    today_d = date.today()
    _clean_seed_images()

    # 1. Staff Accounts
    db.create_staff(
        username="admin",
        password_hash=hash_secret("admin123"),
        name="Admin User",
        role="admin",
        specialty="Administration",
        phone="+91 98400 00001",
        clinic="Chennai City Hospital",
        available=1,
    )

    dr_priya = db.create_staff(
        username="dr.priya",
        password_hash=hash_secret("doctor123"),
        name="Dr. Priya Raman",
        role="doctor",
        specialty="General Physician",
        phone="+91 98400 11111",
        clinic="Chennai City Hospital",
        available=1,
    )

    dr_arun = db.create_staff(
        username="dr.arun",
        password_hash=hash_secret("doctor123"),
        name="Dr. Arun Kumar",
        role="doctor",
        specialty="Cardiologist",
        phone="+91 98400 22222",
        clinic="Chennai City Hospital",
        available=0,  # Unavailable (on leave)
    )

    dr_meena = db.create_staff(
        username="dr.meena",
        password_hash=hash_secret("doctor123"),
        name="Dr. Meena Sharma",
        role="doctor",
        specialty="Diabetologist",
        phone="+91 98400 33333",
        clinic="Chennai City Hospital",
        available=1,
    )

    db.create_staff(
        username="pharma.ravi",
        password_hash=hash_secret("pharma123"),
        name="Ravi",
        role="pharmacist",
        specialty="Pharmacist",
        phone="+91 98400 44444",
        clinic="Chennai City Hospital",
        available=1,
    )

    db.update_settings(
        {
            "hospital_name": "Chennai City Hospital",
            "pharmacy_phone": "+91 98400 55555",
        }
    )

    # 2. Patients & Reminder Times (07:00, 12:00, 19:00)
    lakshmi = db.create_patient("9999999999", hash_secret("1234"), "Lakshmi Ammal", "ta", dr_priya["id"])
    murugan = db.create_patient("9888888888", hash_secret("1111"), "Murugan S", "ta", dr_arun["id"])
    sunita = db.create_patient("9777777777", hash_secret("2222"), "Sunita Devi", "hi", dr_meena["id"])
    john = db.create_patient("9666666666", hash_secret("3333"), "John Peter", "en", dr_priya["id"])
    fatima = db.create_patient("9555555555", hash_secret("4444"), "Fatima B", "en", dr_meena["id"])

    for p in (lakshmi, murugan, sunita, john, fatima):
        db.update_patient(
            p["id"],
            {
                "morning_time": "07:00",
                "afternoon_time": "12:00",
                "night_time": "19:00",
                "food_retry_minutes": 10,
            },
        )

    # 3. Patient 1: Lakshmi Ammal — Published 5 days ago (Paracetamol 7d -> 2d left -> 3-day alert due)
    d5 = (today_d - timedelta(days=5)).isoformat()
    rx1_img = _generate_rx_image(
        "seed_rx_lakshmi.png",
        dr_priya["name"],
        "Chennai City Hospital",
        "Lakshmi Ammal",
        d5,
        [
            "Tab Paracetamol 500mg  1-0-1  after food x 7 days",
            "Cap Vitamin D3         0-1-0  after food x 30 days",
        ],
    )
    rx1 = db.create_prescription(lakshmi["id"], dr_priya["id"], rx1_img, "", "", [])
    tp1_a = db.add_tablet_photo(rx1["id"], lakshmi["id"], _generate_tablet_image("seed_tab_lakshmi_1.png", "round_white", (2, 132, 199)))
    tp1_b = db.add_tablet_photo(rx1["id"], lakshmi["id"], _generate_tablet_image("seed_tab_lakshmi_2.png", "capsule", (217, 119, 6)))
    db.update_prescription_medicines_seed(
        rx1["id"],
        doctor_id=dr_priya["id"],
        follow_up="doctor",
        medicines=[
            {
                "name": "Paracetamol 500mg",
                "form": "tablet",
                "morning": 1,
                "afternoon": 0,
                "night": 1,
                "food": "after",
                "duration_days": 7,
                "ongoing": False,
                "tablet_photo_id": tp1_a["id"],
                "original_text": "Tab Paracetamol 500mg 1-0-1 after food 7 days",
            },
            {
                "name": "Vitamin D3",
                "form": "capsule",
                "morning": 0,
                "afternoon": 1,
                "night": 0,
                "food": "after",
                "duration_days": 30,
                "ongoing": False,
                "tablet_photo_id": tp1_b["id"],
                "original_text": "Cap Vitamin D3 0-1-0 after food 30 days",
            },
        ],
    )
    _backdate_prescription_and_visit(rx1["id"], d5, dr_priya["id"], dr_priya["name"], dr_priya["id"], "Fever & vitamin checkup")
    rx1 = db.get_prescription(rx1["id"])

    # Extra past visits for Lakshmi
    with db.get_db() as conn:
        conn.execute(
            "INSERT INTO visits (patient_id, doctor_id, visit_date, notes) VALUES (?, ?, ?, ?)",
            (lakshmi["id"], dr_priya["id"], f"{(today_d - timedelta(days=24)).isoformat()} 11:00:00", "General wellness consultation"),
        )
        conn.commit()

    # Lakshmi intake logs: mostly adherent over last 5 days (missed one afternoon dose 2 days ago)
    for offset in range(5, 0, -1):
        d_str = (today_d - timedelta(days=offset)).isoformat()
        for med in rx1["medicines"]:
            for slot in ("morning", "afternoon", "night"):
                if med.get(slot) and float(med[slot]) > 0:
                    if offset == 2 and slot == "afternoon":
                        continue
                    db.log_intake(lakshmi["id"], rx1["id"], med["id"], slot, d_str)

    # 4. Patient 2: Murugan S — Published 9 days ago (Aspirin 10d -> 1d left -> 1-day alert due)
    d9 = (today_d - timedelta(days=9)).isoformat()
    rx2_img = _generate_rx_image(
        "seed_rx_murugan.png",
        dr_arun["name"],
        "Chennai City Hospital",
        "Murugan S",
        d9,
        [
            "Tab Amlodipine 5mg  1-0-0  after food (Ongoing)",
            "Tab Aspirin 75mg    0-0-1  after food x 10 days",
        ],
    )
    rx2 = db.create_prescription(murugan["id"], dr_arun["id"], rx2_img, "", "", [])
    tp2_a = db.add_tablet_photo(rx2["id"], murugan["id"], _generate_tablet_image("seed_tab_murugan_1.png", "round_white", (13, 148, 136)))
    tp2_b = db.add_tablet_photo(rx2["id"], murugan["id"], _generate_tablet_image("seed_tab_murugan_2.png", "oval_pink", (190, 24, 93)))
    db.update_prescription_medicines_seed(
        rx2["id"],
        doctor_id=dr_arun["id"],
        follow_up="both",
        medicines=[
            {
                "name": "Amlodipine 5mg",
                "form": "tablet",
                "morning": 1,
                "afternoon": 0,
                "night": 0,
                "food": "after",
                "ongoing": True,
                "tablet_photo_id": tp2_a["id"],
                "original_text": "Tab Amlodipine 5mg 1-0-0 after food ongoing",
            },
            {
                "name": "Aspirin 75mg",
                "form": "tablet",
                "morning": 0,
                "afternoon": 0,
                "night": 1,
                "food": "after",
                "duration_days": 10,
                "ongoing": False,
                "tablet_photo_id": tp2_b["id"],
                "original_text": "Tab Aspirin 75mg 0-0-1 after food 10 days",
            },
        ],
    )
    _backdate_prescription_and_visit(rx2["id"], d9, dr_arun["id"], dr_arun["name"], dr_arun["id"], "Cardiology follow-up")
    rx2 = db.get_prescription(rx2["id"])

    with db.get_db() as conn:
        conn.execute(
            "INSERT INTO visits (patient_id, doctor_id, visit_date, notes) VALUES (?, ?, ?, ?)",
            (murugan["id"], dr_arun["id"], f"{(today_d - timedelta(days=35)).isoformat()} 10:15:00", "Blood pressure baseline"),
        )
        conn.execute(
            "INSERT INTO visits (patient_id, doctor_id, visit_date, notes) VALUES (?, ?, ?, ?)",
            (murugan["id"], dr_priya["id"], f"{(today_d - timedelta(days=2)).isoformat()} 16:00:00", "Cover consultation while Dr. Arun on leave"),
        )
        conn.commit()

    # Murugan intake logs: misses several night doses over the last 7 days
    for offset in range(7, 0, -1):
        d_str = (today_d - timedelta(days=offset)).isoformat()
        for med in rx2["medicines"]:
            if med.get("morning") and float(med["morning"]) > 0:
                db.log_intake(murugan["id"], rx2["id"], med["id"], "morning", d_str)
            # Miss night doses on offsets 1, 3, 4, 6
            if med.get("night") and float(med["night"]) > 0 and offset in (2, 5, 7):
                db.log_intake(murugan["id"], rx2["id"], med["id"], "night", d_str)

    # Seed cross-doctor cover access log (Dr. Priya viewed Murugan's record as cover for Dr. Arun)
    db.log_cross_doctor_access(
        staff_id=dr_priya["id"],
        staff_name=dr_priya["name"],
        patient_id=murugan["id"],
        usual_doctor_id=dr_arun["id"],
        usual_doctor_name=dr_arun["name"],
    )

    # 5. Patient 3: Sunita Devi — Published 14 days ago (Cough syrup 14d -> finished today -> finished alert due)
    d14 = (today_d - timedelta(days=14)).isoformat()
    rx3_img = _generate_rx_image(
        "seed_rx_sunita.png",
        dr_meena["name"],
        "Chennai City Hospital",
        "Sunita Devi",
        d14,
        [
            "Tab Metformin 500mg  1-0-1  with food (Ongoing)",
            "Cough syrup 5 ml     1-1-1  after food x 14 days",
        ],
    )
    rx3 = db.create_prescription(sunita["id"], dr_meena["id"], rx3_img, "", "", [])
    tp3_a = db.add_tablet_photo(rx3["id"], sunita["id"], _generate_tablet_image("seed_tab_sunita_1.png", "round_white", (109, 40, 217)))
    tp3_b = db.add_tablet_photo(rx3["id"], sunita["id"], _generate_tablet_image("seed_tab_sunita_2.png", "syrup_bottle", (245, 158, 11)))
    db.update_prescription_medicines_seed(
        rx3["id"],
        doctor_id=dr_meena["id"],
        follow_up="pharmacy",
        medicines=[
            {
                "name": "Metformin 500mg",
                "form": "tablet",
                "morning": 1,
                "afternoon": 0,
                "night": 1,
                "food": "with",
                "ongoing": True,
                "tablet_photo_id": tp3_a["id"],
                "original_text": "Tab Metformin 500mg 1-0-1 with food ongoing",
            },
            {
                "name": "Cough syrup",
                "form": "syrup",
                "morning": 5,
                "afternoon": 5,
                "night": 5,
                "food": "after",
                "duration_days": 14,
                "ongoing": False,
                "tablet_photo_id": tp3_b["id"],
                "original_text": "Cough syrup 5 ml 1-1-1 after food 14 days",
                "notes": "5 ml per dose",
            },
        ],
    )
    _backdate_prescription_and_visit(rx3["id"], d14, dr_meena["id"], dr_meena["name"], dr_meena["id"], "Diabetes & cough review")
    rx3 = db.get_prescription(rx3["id"])

    with db.get_db() as conn:
        conn.execute(
            "INSERT INTO visits (patient_id, doctor_id, visit_date, notes) VALUES (?, ?, ?, ?)",
            (sunita["id"], dr_meena["id"], f"{(today_d - timedelta(days=42)).isoformat()} 09:30:00", "HbA1c quarterly review"),
        )
        conn.commit()

    # Sunita intake logs: fully adherent over last 7 days
    for offset in range(7, 0, -1):
        d_str = (today_d - timedelta(days=offset)).isoformat()
        for med in rx3["medicines"]:
            for slot in ("morning", "afternoon", "night"):
                if med.get(slot) and float(med[slot]) > 0:
                    db.log_intake(sunita["id"], rx3["id"], med["id"], slot, d_str)

    # 6. Patient 4: John Peter — Unclear prescription with blank flagged fields + 1 tablet photo
    rx4_img = _generate_rx_image(
        "seed_rx_john.png",
        dr_priya["name"],
        "Chennai City Hospital",
        "John Peter",
        today_d.isoformat(),
        [
            "Tab Amoxicillin 500mg  1-0-1  after food x 5 days",
            "(Uploaded by patient — unclear fields flagged)",
        ],
    )
    rx4 = db.create_prescription(
        john["id"],
        dr_priya["id"],
        rx4_img,
        raw_ocr_text="",
        ai_note="Unclear fields detected — not auto-published to patient.",
        status="unclear",
        medicines=[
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
        ],
    )
    db.add_tablet_photo(rx4["id"], john["id"], _generate_tablet_image("seed_tab_john_1.png", "capsule", (13, 148, 136)))
    with db.get_db() as conn:
        conn.execute(
            "INSERT INTO visits (patient_id, doctor_id, visit_date, notes) VALUES (?, ?, ?, ?)",
            (john["id"], dr_priya["id"], f"{(today_d - timedelta(days=20)).isoformat()} 14:30:00", "Initial clinic registration"),
        )
        conn.execute(
            "INSERT INTO visits (patient_id, doctor_id, visit_date, notes) VALUES (?, ?, ?, ?)",
            (john["id"], dr_priya["id"], f"{today_d.isoformat()} 09:15:00", "Uploaded new prescription photo"),
        )
        conn.commit()

    # 7. Patient 5: Fatima B — Full history grouped across Dr. Meena (30 days ago) and Dr. Priya (2 days ago)
    d30 = (today_d - timedelta(days=30)).isoformat()
    rx5a_img = _generate_rx_image(
        "seed_rx_fatima_old.png",
        dr_meena["name"],
        "Chennai City Hospital",
        "Fatima B",
        d30,
        ["Tab Cetirizine 10mg  0-0-1  after food x 7 days"],
    )
    rx5a = db.create_prescription(fatima["id"], dr_meena["id"], rx5a_img, "", "", [])
    tp5a = db.add_tablet_photo(rx5a["id"], fatima["id"], _generate_tablet_image("seed_tab_fatima_1.png", "round_white", (100, 116, 139)))
    db.update_prescription_medicines_seed(
        rx5a["id"],
        doctor_id=dr_meena["id"],
        follow_up="none",
        medicines=[
            {
                "name": "Cetirizine 10mg",
                "form": "tablet",
                "morning": 0,
                "afternoon": 0,
                "night": 1,
                "food": "after",
                "duration_days": 7,
                "ongoing": False,
                "tablet_photo_id": tp5a["id"],
                "original_text": "Tab Cetirizine 10mg 0-0-1 after food 7 days",
            }
        ],
    )
    _backdate_prescription_and_visit(rx5a["id"], d30, dr_meena["id"], dr_meena["name"], dr_meena["id"], "Allergy relief")
    db.dismiss_prescription_alert(rx5a["id"], "finished", today_d.isoformat())  # Already completed & resolved old course

    d2 = (today_d - timedelta(days=2)).isoformat()
    rx5b_img = _generate_rx_image(
        "seed_rx_fatima_cur.png",
        dr_priya["name"],
        "Chennai City Hospital",
        "Fatima B",
        d2,
        [
            "Tab Pantoprazole 40mg  1-0-0  before food x 15 days",
            "Tab Zincovit           1-0-0  after food x 15 days",
        ],
    )
    rx5b = db.create_prescription(fatima["id"], dr_priya["id"], rx5b_img, "", "", [])
    tp5b = db.add_tablet_photo(rx5b["id"], fatima["id"], _generate_tablet_image("seed_tab_fatima_2.png", "oval_pink", (217, 119, 6)))
    tp5c = db.add_tablet_photo(rx5b["id"], fatima["id"], _generate_tablet_image("seed_tab_fatima_3.png", "capsule", (13, 148, 136)))
    db.update_prescription_medicines_seed(
        rx5b["id"],
        doctor_id=dr_priya["id"],
        follow_up="doctor",
        medicines=[
            {
                "name": "Pantoprazole 40mg",
                "form": "tablet",
                "morning": 1,
                "afternoon": 0,
                "night": 0,
                "food": "before",
                "duration_days": 15,
                "ongoing": False,
                "tablet_photo_id": tp5b["id"],
                "original_text": "Tab Pantoprazole 40mg 1-0-0 before food 15 days",
            },
            {
                "name": "Zincovit",
                "form": "capsule",
                "morning": 1,
                "afternoon": 0,
                "night": 0,
                "food": "after",
                "duration_days": 15,
                "ongoing": False,
                "tablet_photo_id": tp5c["id"],
                "original_text": "Tab Zincovit 1-0-0 after food 15 days",
            },
        ],
    )
    _backdate_prescription_and_visit(rx5b["id"], d2, dr_priya["id"], dr_priya["name"], dr_priya["id"], "Gastritis follow-up")
    rx5b = db.get_prescription(rx5b["id"])
    for offset in (2, 1):
        d_str = (today_d - timedelta(days=offset)).isoformat()
        for med in rx5b["medicines"]:
            db.log_intake(fatima["id"], rx5b["id"], med["id"], "morning", d_str)

    # Seed historical food_logs for past days (not today, so demo patients start fresh today)
    for offset in (3, 2, 1):
        d_str = (today_d - timedelta(days=offset)).isoformat()
        db.upsert_food_log(lakshmi["id"], "morning", d_str, 1, f"{d_str} 07:10:00", "yes", None)
        db.upsert_food_log(lakshmi["id"], "afternoon", d_str, 2 if offset == 2 else 1, f"{d_str} 12:15:00", "yes", None)
        db.upsert_food_log(lakshmi["id"], "night", d_str, 1, f"{d_str} 19:12:00", "yes", None)

        db.upsert_food_log(murugan["id"], "morning", d_str, 1, f"{d_str} 07:20:00", "yes", None)
        if offset in (1, 3):
            db.upsert_food_log(murugan["id"], "night", d_str, 3, f"{d_str} 19:35:00", "no", None)
        else:
            db.upsert_food_log(murugan["id"], "night", d_str, 1, f"{d_str} 19:18:00", "yes", None)

        db.upsert_food_log(sunita["id"], "morning", d_str, 1, f"{d_str} 07:05:00", "yes", None)
        db.upsert_food_log(sunita["id"], "afternoon", d_str, 1, f"{d_str} 12:08:00", "yes", None)
        db.upsert_food_log(sunita["id"], "night", d_str, 1, f"{d_str} 19:05:00", "yes", None)


def seed_if_empty():
    if db.count_staff() > 0:
        return
    run_seed()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed PicRx database")
    parser.add_argument("--reset", action="store_true", help="Wipe and re-seed the database")
    args = parser.parse_args()

    if args.reset:
        db.reset_all_tables()
        run_seed()
        print("PicRx database wiped and re-seeded successfully.")
    else:
        db.init_db()
        seed_if_empty()
        print("PicRx seed check completed.")
