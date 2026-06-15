import sqlite3
from werkzeug.security import generate_password_hash

DB_PATH = 'hospital.db'


def get_db():
    """Return a database connection with row_factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables and seed default admin user if not present."""
    conn = get_db()
    cursor = conn.cursor()

    # ── Users table ────────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT    NOT NULL UNIQUE,
            password   TEXT    NOT NULL,
            role       TEXT    NOT NULL CHECK(role IN ('admin', 'doctor', 'receptionist')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ── Patients table ──────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            age        INTEGER NOT NULL,
            disease    TEXT    NOT NULL,
            phone      TEXT    NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ── Doctors table ───────────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT    NOT NULL,
            specialization TEXT    NOT NULL,
            experience     INTEGER NOT NULL,
            phone          TEXT    NOT NULL
        )
    """)

    # ── Appointments table ──────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS nurses (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT    NOT NULL,
            department     TEXT    NOT NULL,
            shift          TEXT    NOT NULL CHECK(shift IN ('Morning', 'Evening', 'Night')),
            experience     INTEGER NOT NULL,
            phone          TEXT    NOT NULL,
            doctor_id      INTEGER REFERENCES doctors(id) ON DELETE SET NULL,
            created_at     DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ── Appointments table ──────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id       INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
            doctor_id        INTEGER NOT NULL REFERENCES doctors(id)  ON DELETE CASCADE,
            appointment_date DATE    NOT NULL,
            status           TEXT    NOT NULL DEFAULT 'scheduled'
                                     CHECK(status IN ('scheduled', 'completed', 'cancelled')),
            notes            TEXT,
            created_at       DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ── Seed default admin user ─────────────────────────────────────────────────
    existing = cursor.execute(
        "SELECT id FROM users WHERE username = 'admin'"
    ).fetchone()

    if not existing:
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ('admin', generate_password_hash('admin123'), 'admin')
        )
        # Seed a sample doctor-role user
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ('doctor1', generate_password_hash('doctor123'), 'doctor')
        )
        # Seed a receptionist-role user
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ('reception1', generate_password_hash('recep123'), 'receptionist')
        )

    conn.commit()
    conn.close()
    print("Database initialised successfully.")


# ══════════════════════════════════════════════════════════════════════════════
#  USER helpers
# ══════════════════════════════════════════════════════════════════════════════

def get_user_by_username(username):
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    return user


def get_user_by_id(user_id):
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return user


def get_all_users():
    conn = get_db()
    users = conn.execute(
        "SELECT id, username, role, created_at FROM users ORDER BY id"
    ).fetchall()
    conn.close()
    return users


# ══════════════════════════════════════════════════════════════════════════════
#  PATIENT helpers
# ══════════════════════════════════════════════════════════════════════════════

def get_all_patients():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM patients ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return rows


def get_patient_by_id(patient_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM patients WHERE id = ?", (patient_id,)
    ).fetchone()
    conn.close()
    return row


def add_patient(name, age, disease, phone):
    conn = get_db()
    conn.execute(
        "INSERT INTO patients (name, age, disease, phone) VALUES (?, ?, ?, ?)",
        (name, int(age), disease, phone)
    )
    conn.commit()
    conn.close()


def update_patient(patient_id, name, age, disease, phone):
    conn = get_db()
    conn.execute(
        "UPDATE patients SET name=?, age=?, disease=?, phone=? WHERE id=?",
        (name, int(age), disease, phone, patient_id)
    )
    conn.commit()
    conn.close()


def delete_patient(patient_id):
    conn = get_db()
    conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    conn.commit()
    conn.close()


def count_patients():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
    conn.close()
    return count


# ══════════════════════════════════════════════════════════════════════════════
#  DOCTOR helpers
# ══════════════════════════════════════════════════════════════════════════════

def get_all_doctors():
    conn = get_db()
    rows = conn.execute("SELECT * FROM doctors ORDER BY id DESC").fetchall()
    conn.close()
    return rows


def get_doctor_by_id(doctor_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM doctors WHERE id = ?", (doctor_id,)
    ).fetchone()
    conn.close()
    return row


def add_doctor(name, specialization, experience, phone):
    conn = get_db()
    conn.execute(
        "INSERT INTO doctors (name, specialization, experience, phone) VALUES (?, ?, ?, ?)",
        (name, specialization, int(experience), phone)
    )
    conn.commit()
    conn.close()


def update_doctor(doctor_id, name, specialization, experience, phone):
    conn = get_db()
    conn.execute(
        "UPDATE doctors SET name=?, specialization=?, experience=?, phone=? WHERE id=?",
        (name, specialization, int(experience), phone, doctor_id)
    )
    conn.commit()
    conn.close()


def delete_doctor(doctor_id):
    conn = get_db()
    conn.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
    conn.commit()
    conn.close()


def count_doctors():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM doctors").fetchone()[0]
    conn.close()
    return count


# ══════════════════════════════════════════════════════════════════════════════
#  APPOINTMENT helpers
# ══════════════════════════════════════════════════════════════════════════════

def get_all_appointments():
    conn = get_db()
    rows = conn.execute("""
        SELECT a.id, a.appointment_date, a.status, a.notes,
               p.name AS patient_name,
               d.name AS doctor_name,
               d.specialization
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors  d ON a.doctor_id  = d.id
        ORDER BY a.appointment_date DESC
    """).fetchall()
    conn.close()
    return rows


def get_appointment_by_id(appt_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM appointments WHERE id = ?", (appt_id,)
    ).fetchone()
    conn.close()
    return row


def add_appointment(patient_id, doctor_id, appointment_date, status, notes):
    conn = get_db()
    conn.execute(
        """INSERT INTO appointments
           (patient_id, doctor_id, appointment_date, status, notes)
           VALUES (?, ?, ?, ?, ?)""",
        (patient_id, doctor_id, appointment_date, status, notes)
    )
    conn.commit()
    conn.close()


def update_appointment(appt_id, patient_id, doctor_id, appointment_date, status, notes):
    conn = get_db()
    conn.execute(
        """UPDATE appointments
           SET patient_id=?, doctor_id=?, appointment_date=?, status=?, notes=?
           WHERE id=?""",
        (patient_id, doctor_id, appointment_date, status, notes, appt_id)
    )
    conn.commit()
    conn.close()


def delete_appointment(appt_id):
    conn = get_db()
    conn.execute("DELETE FROM appointments WHERE id = ?", (appt_id,))
    conn.commit()
    conn.close()


def count_appointments():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    conn.close()
    return count


def count_today_appointments():
    conn = get_db()
    count = conn.execute(
        "SELECT COUNT(*) FROM appointments WHERE appointment_date = DATE('now')"
    ).fetchone()[0]
    conn.close()
    return count


def count_appointments_by_status():
    conn = get_db()
    rows = conn.execute(
        "SELECT status, COUNT(*) as cnt FROM appointments GROUP BY status"
    ).fetchall()
    conn.close()
    return {row['status']: row['cnt'] for row in rows}


def get_recent_patients(limit=5):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM patients ORDER BY created_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows


def get_upcoming_appointments(limit=5):
    conn = get_db()
    rows = conn.execute("""
        SELECT a.id, a.appointment_date, a.status,
               p.name AS patient_name,
               d.name AS doctor_name
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors  d ON a.doctor_id  = d.id
        WHERE a.appointment_date >= DATE('now')
          AND a.status = 'scheduled'
        ORDER BY a.appointment_date ASC
        LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return rows


# ══════════════════════════════════════════════════════════════════════════════
#  NURSE helpers
# ══════════════════════════════════════════════════════════════════════════════

def get_all_nurses():
    conn = get_db()
    rows = conn.execute("""
        SELECT n.*, d.name AS doctor_name 
        FROM nurses n 
        LEFT JOIN doctors d ON n.doctor_id = d.id 
        ORDER BY n.id DESC
    """).fetchall()
    conn.close()
    return rows


def get_nurse_by_id(nurse_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM nurses WHERE id = ?", (nurse_id,)
    ).fetchone()
    conn.close()
    return row


def add_nurse(name, department, shift, experience, phone, doctor_id):
    conn = get_db()
    conn.execute(
        "INSERT INTO nurses (name, department, shift, experience, phone, doctor_id) VALUES (?, ?, ?, ?, ?, ?)",
        (name, department, shift, int(experience), phone, doctor_id)
    )
    conn.commit()
    conn.close()


def update_nurse(nurse_id, name, department, shift, experience, phone, doctor_id):
    conn = get_db()
    conn.execute(
        "UPDATE nurses SET name=?, department=?, shift=?, experience=?, phone=?, doctor_id=? WHERE id=?",
        (name, department, shift, int(experience), phone, doctor_id, nurse_id)
    )
    conn.commit()
    conn.close()


def delete_nurse(nurse_id):
    conn = get_db()
    conn.execute("DELETE FROM nurses WHERE id = ?", (nurse_id,))
    conn.commit()
    conn.close()


def count_nurses():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM nurses").fetchone()[0]
    conn.close()
    return count
