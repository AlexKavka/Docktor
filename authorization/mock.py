import json
import uuid
import sqlite3
import hashlib
import secrets
from django.http import JsonResponse, HttpResponse


from authorization.utils import *

MOCK_USERS = [
    {
        "id": "1",
        "email": "admin@company.com",
        "password": hash_password("admin123"),
        "role": "admin",
        "resources": ["users", "products", "orders", "settings"],
        "name": "Администратор"
    },
    {
        "id": "2",
        "email": "manager@company.com",
        "password": hash_password("manager456"),
        "role": "manager",
        "resources": ["products", "orders"],
        "name": "Менеджер"
    },
    {
        "id": "3",
        "email": "user@company.com",
        "password": hash_password("user789"),
        "role": "user",
        "resources": ["profile", "orders"],
        "name": "Обычный пользователь"
    },
    {
        "id": "4",
        "email": "guest@company.com",
        "password": hash_password("guest000"),
        "role": "guest",
        "resources": ["catalog"],
        "name": "Гость"
    }
]


def check_login(email, password):
    try:
        conn = sqlite3.connect('data.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT 
                u.id as user_id,
                u.email,
                u.password_hash,
                u.salt,
                u.role,
                u.is_active,
                p.id as patient_id,
                p.first_name,
                p.last_name,
                p.middle_name,
                p.phone,
                p.birth_date,
                p.gender,
                p.address,
                ph.blood_type,
                ph.height_cm as height,
                ph.weight_kg as weight,
                ph.bmi,
                ph.medications_details as medication_details,
                ph.smoking_status,
                ph.alcohol_use
            FROM users u
            LEFT JOIN patient_profiles p ON u.id = p.user_id
            LEFT JOIN patient_health ph ON p.id = ph.patient_id
            WHERE u.email = ?
        ''', (email,))

        row = cursor.fetchone()

        if not row:
            conn.close()
            return None

        stored_hash = row['password_hash']
        salt = row['salt']

        input_hash = hashlib.sha256((password + salt).encode()).hexdigest()

        if input_hash != stored_hash:
            conn.close()
            return None

        if not row['is_active']:
            conn.close()
            return None

        user_data = dict(row)

        conn.close()
        return user_data

    except Exception as e:
        print(f"Ошибка в check_login: {e}")
        return None


def get_user_by_email(email):
    for user in MOCK_USERS:
        if user['email'] == email:
            return user
    return None


def get_user_by_id(user_id):
    for user in MOCK_USERS:
        if user['id'] == user_id:
            return user
    return None


def add_user(email, password, name, surname):
    try:
        email = str(email).strip()
        password = str(password).strip()

        conn = sqlite3.connect('data.db')
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            conn.close()
            return []

        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()

        cursor.execute('''
            INSERT INTO users (email, password_hash, salt, role, is_active)
            VALUES (?, ?, ?, 'patient', True)
        ''', (email, password_hash, salt))

        user_id = cursor.lastrowid

        cursor.execute('''
            INSERT INTO patient_profiles (user_id, first_name, last_name)
            VALUES (?, ?, ?)
        ''', (user_id, name, surname))

        patient_id = cursor.lastrowid

        cursor.execute('''
            INSERT INTO patient_health (patient_id)
            VALUES (?)
        ''', (patient_id,))

        health_id = cursor.lastrowid

        conn.commit()

        cursor.execute('''
            SELECT 
                u.id as user_id,
                u.email,
                u.role,
                p.id as patient_id,
                p.first_name,
                p.last_name,
                p.phone,
                p.birth_date,
                ph.id as health_id,
                ph.blood_type,
                ph.height_cm,
                ph.weight_kg,
                ph.bmi,
                ph.medications_details,
                ph.smoking_status,
                ph.alcohol_use
            FROM users u
            LEFT JOIN patient_profiles p ON u.id = p.user_id
            LEFT JOIN patient_health ph ON p.id = ph.patient_id
            WHERE u.id = ?
        ''', (user_id,))

        result = cursor.fetchone()
        print(1)
        if result:
            user_data = dict(result)
            conn.close()
            return [user_data]

        conn.close()
        return []

    except Exception as e:
        print(f"Ошибка при добавлении пользователя: {e}")
        if 'conn' in locals():
            conn.close()
        return []



def update_user_resources(user_data):
    print(json.dumps(user_data))
    user = user_data.get('user', {})
    user_id = user.get('id')

    if not user_id:
        return {
            'success': False,
            'message': 'Ошибка: user_id не найден',
            'updated_tables': []
        }

    profile_data = user_data.get('patient_profile')
    health_data = user_data.get('patient_health')

    normalized_profile = {
        'first_name': profile_data.get('first_name', ''),
        'last_name': profile_data.get('last_name', ''),
        'middle_name': profile_data.get('middle_name', ''),
        'birth_date': profile_data.get('birth_date', ''),
        'gender': profile_data.get('gender', ''),
        'phone': profile_data.get('phone', ''),
        'address': profile_data.get('address', '')
    }

    normalized_health = {
        'blood_type': health_data.get('blood_type', ''),
        'height': health_data.get('height', ''),
        'weight': health_data.get('weight', ''),
        'medications_details': health_data.get('medications_details', ''),
        'smoking_status': health_data.get('smoking_status', ''),
        'alcohol_use': health_data.get('alcohol_use', '')
    }

    updated_tables = []

    try:
        # Подключаемся к базе данных
        conn = sqlite3.connect('data.db')
        cursor = conn.cursor()

        try:

            cursor.execute("SELECT id FROM patient_profiles WHERE user_id = ?", (user_id,))
            profile_exists = cursor.fetchone() is not None

            if profile_exists:

                cursor.execute("""
                        UPDATE patient_profiles 
                        SET first_name = ?, last_name = ?, middle_name = ?, 
                            birth_date = ?, gender = ?, phone = ?, address = ?
                        WHERE user_id = ?
                    """, (
                    normalized_profile['first_name'],
                    normalized_profile['last_name'],
                    normalized_profile['middle_name'],
                    normalized_profile['birth_date'],
                    normalized_profile['gender'],
                    normalized_profile['phone'],
                    normalized_profile['address'],
                    user_id
                ))
            else:

                cursor.execute("""
                        INSERT INTO patient_profiles 
                        (user_id, first_name, last_name, middle_name, birth_date, 
                         gender, phone, address)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                    user_id,
                    normalized_profile['first_name'],
                    normalized_profile['last_name'],
                    normalized_profile['middle_name'],
                    normalized_profile['birth_date'],
                    normalized_profile['gender'],
                    normalized_profile['phone'],
                    normalized_profile['address']
                ))

            updated_tables.append('patient_profiles')

        except Exception as e:
            print(f"Ошибка обновления patient_profile: {e}")


        try:

            cursor.execute("SELECT id FROM patient_health WHERE patient_id = ?", (user_id,))
            health_exists = cursor.fetchone() is not None

            height = int(normalized_health['height']) if normalized_health['height'] else None
            weight = float(normalized_health['weight']) if normalized_health['weight'] else None

            if health_exists:

                cursor.execute("""
                        UPDATE patient_health 
                        SET blood_type = ?, height_cm = ?, weight_kg = ?, 
                            medications_details = ?, smoking_status = ?, alcohol_use = ?
                        WHERE patient_id = ?
                    """, (
                    normalized_health['blood_type'],
                    height,
                    weight,
                    normalized_health['medications_details'],
                    normalized_health['smoking_status'],
                    normalized_health['alcohol_use'],
                    user_id
                ))
            else:
                cursor.execute("""
                        INSERT INTO patient_health 
                        (user_id, blood_type, height, weight, medications_details, 
                         smoking_status, alcohol_use)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                    user_id,
                    normalized_health['blood_type'],
                    height,
                    weight,
                    normalized_health['medications_details'],
                    normalized_health['smoking_status'],
                    normalized_health['alcohol_use']
                ))

            updated_tables.append('patient_health')

        except Exception as e:
            print(f"Ошибка обновления patient_health: {e}")
            print(json.dumps(user_data))

        conn.commit()

    except Exception as e:
        if conn:
            conn.rollback()
        return {
            'success': False,
            'message': f'Неожиданная ошибка: {str(e)}',
            'updated_tables': [],
            'user_id': user_id
        }

def get_all_users():
    return MOCK_USERS

def get_users_by_role(role):
    return [user for user in MOCK_USERS if user['role'] == role]


def get_available_slots(slots, start_time, end_time, slot_duration):
    """Преобразует массив слотов в список доступных времен"""
    available = []

    # Разбираем время начала и конца
    start_h, start_m = map(int, start_time.split(':'))
    end_h, end_m = map(int, end_time.split(':'))

    current_hour = start_h
    current_minute = start_m
    slot_index = 0

    while current_hour < end_h or (current_hour == end_h and current_minute < end_m):
        if slot_index < len(slots) and slots[slot_index]:  # True = доступен
            time_str = f"{current_hour:02d}:{current_minute:02d}"
            available.append(time_str)

        # Увеличиваем время на длительность слота
        current_minute += slot_duration
        if current_minute >= 60:
            current_hour += 1
            current_minute -= 60

        slot_index += 1

    return available


def create_appointment(request):
    """Создает запись к врачу"""
    if request.method == 'POST':
        user_data = request.session.get('user_data')
        if not user_data:
            return JsonResponse({'success': False, 'error': 'Не авторизован'})

        user_id = user_data['user']['id']
        doctor_id = request.POST.get('doctor_id')
        appointment_date = request.POST.get('date')
        appointment_time = request.POST.get('time')
        reason = request.POST.get('reason', '')

        try:
            conn = sqlite3.connect('data.db')
            cursor = conn.cursor()

            # Создаем запись
            cursor.execute("""
                INSERT INTO appointments 
                (patient_id, doctor_id, appointment_date, appointment_time, reason, status, created_at)
                VALUES (?, ?, ?, ?, ?, 'pending', datetime('now'))
            """, (user_id, doctor_id, appointment_date, appointment_time, reason))

            # Помечаем слот как занятый в расписании врача
            cursor.execute("""
                SELECT slots_json, start_time, end_time, slot_duration
                FROM doctor_schedule 
                WHERE doctor_id = ? AND date = ?
            """, (doctor_id, appointment_date))

            schedule_data = cursor.fetchone()
            if schedule_data:
                slots_json, start_time, end_time, slot_duration = schedule_data
                slots = json.loads(slots_json)

                # Находим индекс слота для данного времени
                slot_index = get_slot_index(appointment_time, start_time, end_time, slot_duration)
                if slot_index is not None and slot_index < len(slots):
                    slots[slot_index] = False  # Помечаем как занятый

                    # Обновляем расписание
                    cursor.execute("""
                        UPDATE doctor_schedule 
                        SET slots_json = ?
                        WHERE doctor_id = ? AND date = ?
                    """, (json.dumps(slots), doctor_id, appointment_date))

            conn.commit()
            conn.close()

            return JsonResponse({
                'success': True,
                'message': 'Запись успешно создана!'
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })

    return JsonResponse({'success': False, 'error': 'Invalid request'})


def get_slot_index(appointment_time, start_time, end_time, slot_duration):
    """Находит индекс слота для заданного времени"""

    # Конвертируем время в минуты
    def time_to_minutes(time_str):
        h, m = map(int, time_str.split(':'))
        return h * 60 + m

    appointment_minutes = time_to_minutes(appointment_time)
    start_minutes = time_to_minutes(start_time)
    end_minutes = time_to_minutes(end_time)

    if start_minutes <= appointment_minutes < end_minutes:
        slot_index = (appointment_minutes - start_minutes) // slot_duration
        return slot_index

    return None