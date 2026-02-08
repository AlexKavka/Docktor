import sqlite3
import json
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("DROP TABLE IF EXISTS users")

cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    role TEXT DEFAULT 'patient' CHECK(role IN ('patient', 'doctor', 'admin')),
    is_active BOOLEAN DEFAULT 1
)
''')

cursor.execute("DROP TABLE IF EXISTS patient_profiles")

cursor.execute('''
CREATE TABLE IF NOT EXISTS patient_profiles (
    id INTEGER PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    middle_name TEXT,
    birth_date DATE,
    gender TEXT CHECK(gender IN ('male', 'female', 'other')),
    phone TEXT,
    address TEXT,
    insurance_policy TEXT,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
)
''')

cursor.execute("DROP TABLE IF EXISTS patient_health")

cursor.execute('''
CREATE TABLE IF NOT EXISTS patient_health (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    blood_type TEXT CHECK(blood_type IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'unknown')),
    height_cm INTEGER,
    weight_kg DECIMAL(5,2),
    bmi DECIMAL(4,2),
    medications_details TEXT,
    smoking_status TEXT CHECK(smoking_status IN ('never', 'former', 'current', '')),
    alcohol_use TEXT CHECK(alcohol_use IN ('never', 'occasional', 'regular', '')),
    FOREIGN KEY (patient_id) REFERENCES patient_profiles (id) ON DELETE CASCADE
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    specialization TEXT NOT NULL,
    room TEXT,
    phone TEXT,
    email TEXT,
    is_active BOOLEAN DEFAULT 1
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS doctor_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER NOT NULL,
    date DATE NOT NULL,
    slots_json TEXT NOT NULL, 
    start_time TEXT DEFAULT '09:00',
    end_time TEXT DEFAULT '17:00',
    slot_duration INTEGER DEFAULT 30,
    FOREIGN KEY (doctor_id) REFERENCES doctors (id) ON DELETE CASCADE,
    UNIQUE(doctor_id, date)
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NOT NULL,
    date DATE NOT NULL,
    slot_index INTEGER NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patient_profiles (id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors (id) ON DELETE CASCADE,
    UNIQUE(doctor_id, date, slot_index)
)
''')

# ==================== ТЕСТОВЫЕ ДАННЫЕ ====================

doctors = [
    ("Анна", "Петрова", "Кардиолог", "101", "+7-911-111-1111", "petrova@hospital.ru"),
    ("Мария", "Иванова", "Терапевт", "201", "+7-911-111-1113", "ivanova@hospital.ru"),
    ("Дмитрий", "Попов", "Невролог", "301", "+7-911-111-1116", "popov@hospital.ru"),
    ("Алексей", "Новиков", "Хирург", "401", "+7-911-111-1118", "novikov@hospital.ru"),
    ("Андрей", "Морозов", "Ортопед", "501", "+7-911-111-1119", "morozov@hospital.ru"),
    ("Наталья", "Волкова", "ЛОР", "601", "+7-911-111-1120", "volkova@hospital.ru"),
    ("Виктор", "Соловьев", "Офтальмолог", "701", "+7-911-111-1121", "soloviev@hospital.ru")
]

cursor.executemany('''
INSERT INTO doctors (first_name, last_name, specialization, room, phone, email)
VALUES (?, ?, ?, ?, ?, ?)
''', doctors)

cursor.execute("SELECT id FROM doctors WHERE is_active = 1")
doctor_ids = [row[0] for row in cursor.fetchall()]

dates = [
    "2024-02-09", "2024-02-10", "2024-02-11", "2024-02-12",
    "2024-02-13", "2024-02-14", "2024-02-15", "2024-02-16"
]

schedule_count = 0

for doctor_id in doctor_ids:
    for date_str in dates:
        slots_array = [True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True]

        slots_json = json.dumps(slots_array)

        cursor.execute('''
        INSERT INTO doctor_schedule 
        (doctor_id, date, slots_json, start_time, end_time, slot_duration)
        VALUES (?, ?, ?, '09:00', '17:00', 30)
        ''', (doctor_id, date_str, slots_json))

        schedule_count += 1

conn.commit()
cursor.close()
conn.close()