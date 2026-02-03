import uuid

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

def find_user_by_email(email):
    for user in MOCK_USERS:
        if user["email"].lower() == email.lower():
            return user
    return None

def check_login(email, password):
    user = find_user_by_email(email)
    if user and check_password(password, user["password"]):
        return user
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


def add_user(email, name, password, role="user"):

    if get_user_by_email(email):
        return None

    resources_map = {
        'admin': ["users", "products", "orders", "settings", "profile"],
        'manager': ["products", "orders", "profile"],
        'user': ["profile", "orders"]
    }

    new_user = {
        "id": str(uuid.uuid4()),
        "email": email,
        "password": hash_password(password),
        "role": role,
        "resources": resources_map.get(role, ["profile", "orders"]),
        "name": name
    }

    MOCK_USERS.append(new_user)

    return new_user


def update_user_resources(user_id, new_resources):
    user = get_user_by_id(user_id)
    if user:
        user['resources'] = new_resources
        return True
    return False


def delete_user(user_id):
    global MOCK_USERS
    for i, user in enumerate(MOCK_USERS):
        if user['id'] == user_id:
            deleted_user = MOCK_USERS.pop(i)
            return deleted_user
    return None


def get_all_users():
    return MOCK_USERS


def get_users_by_role(role):
    return [user for user in MOCK_USERS if user['role'] == role]