from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
import datetime
from django.db import connection
from authorization.mock import *
from authorization.utils import *

def Aform(request):
    if request.user.is_authenticated:
        return redirect('/authorization/account/')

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
            token = create_token(user['id'], user['email'], user['role'])
            request.session['user_data'] = {
                'id': user['id'],
                'email': user['email'],
                'name': user['name'],
                'role': user['role'],
                'resources': user.get('resources', [])
            }

            request.session.modified = True

            is_api_request = request.headers.get('Accept') == 'application/json'

            if is_api_request:
                return JsonResponse({
                    'success': True,
                    'token': token,
                    'user': {
                        'email': user['email'],
                        'name': user['name'],
                        'role': user['role']
                    }
                })
            else:
                return redirect('/authorization/account/')

        else:
            if request.headers.get('Accept') == 'application/json':
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid credentials'
                }, status=401)
            else:
                return redirect('/authorization/')

    return redirect('/authorization/')

def account(request):
    user_data = request.session.get('user_data')
    print(user_data)

    if not request.user:
        return redirect('/authorization/')

    return render(request, 'account.html', {'user': user_data})


def logout(request):
    request.session.flush()
    return redirect('/authorization/')


def register(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        name = request.POST.get('name', '').strip()
        password = request.POST.get('password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()
        role = request.POST.get('role', 'user')

        form_data = {
            'email': email,
            'name': name,
            'role': role,
        }

        errors = {}

        if not email or '@' not in email:
            errors['email'] = 'Введите корректный email'

        if not name or len(name) < 2:
            errors['name'] = 'Имя должно содержать минимум 2 символа'

        if not password or len(password) < 6:
            errors['password'] = 'Пароль должен содержать минимум 6 символов'

        if password != confirm_password:
            errors['confirm_password'] = 'Пароли не совпадают'

        if errors:
            return render(request, 'registration.html', {
                'error': 'Пожалуйста, исправьте ошибки в форме',
                'field_errors': errors,
                'form_data': form_data
            })

        new_user = add_user(email, name, password, role)

        if not new_user:
            return render(request, 'registration.html', {
                'error': 'Пользователь с таким email уже существует',
                'form_data': form_data
            })

        request.session['user_data'] = {
            'id': new_user['id'],
            'email': new_user['email'],
            'name': new_user['name'],
            'role': new_user['role'],
            'resources': new_user['resources']
        }

        return redirect('/authorization/account/')

    return render(request, 'registration.html')
