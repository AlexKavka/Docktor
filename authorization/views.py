from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from authorization.mock import *
from authorization.utils import *
import json
import sqlite3
from datetime import datetime, timedelta

def Aform(request):
    return render(request, 'authorization.html',)

def Rform(request):
    return render(request, 'registration.html')

def registrate(request):
    return redirect('/authorization/registration/')

def enter(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        user = check_login(email, password)

        if user:
            request.session['user_data'] = {
                'user': {
                    'id': user['user_id'],
                    'email': user['email']
                },
                'patient_profile': {
                    'first_name': user['first_name'],
                    'last_name': user['last_name'],
                    'middle_name': user['middle_name'],
                    'birth_date': user['birth_date'],
                    'gender': user['gender'],
                    'phone': user['phone'],
                    'address': user['address']
                },
                'patient_health': {
                    'blood_type': user['blood_type'],
                    'height': user['height'],
                    'weight': user['weight'],
                    'medication_details': user['medication_details'],
                    'smoking_status': user['smoking_status'],
                    'alcohol_use': user['alcohol_use']
                }
            }
        else:
            if request.headers.get('Accept') == 'application/json':
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid credentials'
                }, status=401)
            else:
                return redirect('/authorization/')

    return redirect('/authorization/account/')

def account(request):
    user_data = request.session.get('user_data')

    if not request.user:
        return redirect('/authorization/')

    context = {
        'user': user_data.get('user', {}),
        'patient_profile': user_data.get('patient_profile', {}),
        'patient_health': user_data.get('patient_health', {})
    }

    return render(request, 'account.html', context)

def logout(request):
    request.session.flush()
    return redirect('/authorization/')

def update(request):
    user_data = request.session.get('user_data')

    user_data.setdefault('patient_profile', {}).update({
        'first_name': request.POST.get('first_name', ''),
        'last_name': request.POST.get('last_name', ''),
        'middle_name': request.POST.get('middle_name', ''),
        'birth_date': request.POST.get('birth_date', ''),
        'gender': request.POST.get('gender', ''),
        'phone': request.POST.get('phone', ''),
        'address': request.POST.get('address', '')
    })

    user_data.setdefault('patient_health', {}).update({
        'blood_type': request.POST.get('blood_type', ''),
        'height_cm': request.POST.get('height_cm', ''),
        'weight_kg': request.POST.get('weight_kg', ''),
        'medications_details': request.POST.get('medications_details', ''),
        'smoking_status': request.POST.get('smoking_status', ''),
        'alcohol_use': request.POST.get('alcohol_use', '')
    })

    request.session['user_data'] = user_data
    request.session.modified = True

    update_user_resources(user_data)
    context = user_data

    return render(request, 'account.html', context)

def register(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()
        name = request.POST.get('first_name', '').strip()
        surname = request.POST.get('last_name', '').strip()

        errors = {}

        if not email or '@' not in email:
            errors['email'] = 'Введите корректный email'

        if not password or len(password) < 6:
            errors['password'] = 'Пароль должен содержать минимум 6 символов'

        if errors:
            return render(request, 'registration.html', {
                'error': 'Пожалуйста, исправьте ошибки в форме',
                'field_errors': errors
            })

        user = add_user(email, password, name, surname)

        if not user:
            return render(request, 'registration.html', {
                'error': 'Пользователь с таким email уже существует'
            })

        print(user)
        request.session['user_data'] = {
            'user': {
                'id': user[0][0],
                'email': user[0][1]
            },
            'patient_profile': {
                'first_name': user[0][4],
                'last_name': user[0][5],
                'middle_name': '',
                'birth_date': '',
                'gender': '',
                'phone': '',
                'address': ''
            },
            'patient_health': {
                'blood_type': '',
                'height': '',
                'weight': '',
                'medication_details': '',
                'smoking_status': '',
                'alcohol_use': ''
            }
        }

        return redirect('/authorization/account/')

    return render(request, 'registration.html')


def zapis(request):
    user_data = request.session.get('user_data')
    if not user_data:
        return redirect('/authorization/')

    conn = sqlite3.connect('data.db')
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, first_name, last_name, specialization, room, phone, email
        FROM doctors 
        WHERE is_active = 1
        ORDER BY last_name, first_name
    """)

    doctors = []
    for row in cursor.fetchall():
        doctors.append({
            'id': row[0],
            'first_name': row[1],
            'last_name': row[2],
            'specialization': row[3],
            'room': row[4],
            'phone': row[5],
            'email': row[6],
            'full_name': f"{row[1]} {row[2]}"
        })

    today = datetime.now().date()
    week_dates = [(today + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(7)]

    for doctor in doctors:
        doctor['schedule'] = {}

        for date_str in week_dates:
            cursor.execute("""
                SELECT slots_json, start_time, end_time, slot_duration
                FROM doctor_schedule 
                WHERE doctor_id = ? AND date = ?
            """, (doctor['id'], date_str))

            schedule_data = cursor.fetchone()
            if schedule_data:
                slots_json, start_time, end_time, slot_duration = schedule_data

                try:
                    slots = json.loads(slots_json)

                    available_slots = get_available_slots(slots, start_time, end_time, slot_duration)
                    doctor['schedule'][date_str] = {
                        'available_slots': available_slots,
                        'start_time': start_time,
                        'end_time': end_time,
                        'slot_duration': slot_duration
                    }
                except:
                    doctor['schedule'][date_str] = {'available_slots': []}
            else:
                doctor['schedule'][date_str] = {
                    'available_slots': [],
                    'start_time': '09:00',
                    'end_time': '17:00',
                    'slot_duration': 30
                }

    conn.close()

    context = {
        'user': user_data.get('user', {}),
        'doctors': doctors,
        'week_dates': week_dates,
        'today': today.strftime('%Y-%m-%d'),
        'formatted_dates': [
            {
                'date': date_str,
                'display': (datetime.strptime(date_str, '%Y-%m-%d')).strftime('%d.%m.%Y'),
                'day_name': (datetime.strptime(date_str, '%Y-%m-%d')).strftime('%A')
            }
            for date_str in week_dates
        ]
    }

    return render(request, 'zapis.html', context)


def create_appointment(request):
    if request.method == 'POST':
        user_data = request.session.get('user_data')
        if not user_data:
            return JsonResponse({'success': False, 'error': 'Не авторизован'})

        user_id = user_data['user']['id']
        doctor_id = request.POST.get('doctor_id')
        date = request.POST.get('date')
        slot_index = request.POST.get('slot_index')

        if not all([doctor_id, date, slot_index]):
            return JsonResponse({'success': False, 'error': 'Не все данные заполнены'})

        conn = None
        try:
            conn = sqlite3.connect('data.db')
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id FROM patient_profiles WHERE user_id = ?
            """, (user_id,))

            patient_profile = cursor.fetchone()
            if not patient_profile:
                return JsonResponse({
                    'success': False,
                    'error': 'Профиль пациента не найден'
                })

            patient_id = patient_profile[0]
            slot_index_int = int(slot_index)

            cursor.execute("""
                SELECT id FROM appointments 
                WHERE doctor_id = ? AND date = ? AND slot_index = ?
            """, (doctor_id, date, slot_index_int))

            if cursor.fetchone():
                return JsonResponse({
                    'success': False,
                    'error': 'Это время уже занято'
                })

            cursor.execute("""
                INSERT INTO appointments 
                (patient_id, doctor_id, date, slot_index, created_at)
                VALUES (?, ?, ?, ?, datetime('now'))
            """, (patient_id, doctor_id, date, slot_index_int))

            conn.commit()


            return JsonResponse({
                'success': True,
                'message': 'Запись успешно создана!'
            })

        except sqlite3.IntegrityError as e:
            if conn:
                conn.rollback()
            return JsonResponse({
                'success': False,
                'error': 'Ошибка: это время уже занято'
            })
        except Exception as e:
            if conn:
                conn.rollback()
            return JsonResponse({
                'success': False,
                'error': f'Ошибка: {str(e)}'
            })
        finally:
            if conn:
                conn.close()

    return JsonResponse({'success': False, 'error': 'Неверный метод запроса'})