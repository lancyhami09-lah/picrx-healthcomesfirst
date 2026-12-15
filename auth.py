from functools import wraps
from flask import jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import database as db


def hash_secret(raw_secret):
    return generate_password_hash(str(raw_secret))


def verify_secret(secret_hash, raw_secret):
    if not secret_hash:
        return False
    return check_password_hash(secret_hash, str(raw_secret))


def login_patient_session(patient):
    session.clear()
    session["portal"] = "patient"
    session["patient_id"] = patient["id"]
    session["patient_lang"] = patient.get("language", "en")


def login_staff_session(staff):
    session.clear()
    session["portal"] = "staff"
    session["staff_id"] = staff["id"]
    session["staff_role"] = staff["role"]
    session["staff_name"] = staff["name"]


def logout_session():
    session.clear()


def current_patient():
    if session.get("portal") != "patient" or not session.get("patient_id"):
        return None
    return db.get_patient_by_id(session["patient_id"])


def current_staff():
    if session.get("portal") != "staff" or not session.get("staff_id"):
        return None
    return db.get_staff_by_id(session["staff_id"])


def patient_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        patient = current_patient()
        if not patient:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Patient authentication required."}), 401
            return redirect(url_for("login_page"))
        return fn(patient, *args, **kwargs)
    return wrapper


def staff_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            staff = current_staff()
            if not staff:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Staff authentication required."}), 401
                return redirect(url_for("login_page"))
            if allowed_roles and staff["role"] not in allowed_roles:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Forbidden for your staff role."}), 403
                return redirect(url_for("staff_dashboard"))
            return fn(staff, *args, **kwargs)
        return wrapper
    return decorator
