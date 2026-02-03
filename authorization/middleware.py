from django.utils.deprecation import MiddlewareMixin
from authorization.utils import verify_token
from authorization.mock import find_user_by_email


class AuthMiddleware(MiddlewareMixin):

    def process_request(self, request):
        # Всегда сбрасываем request.user в начале
        request.user = None

        # ТОЛЬКО если есть email в сессии И сессия не пустая
        if request.session and not request.session.is_empty():
            user_email = request.session.get('email')
            if user_email:
                user = find_user_by_email(user_email)
                if user:
                    request.user = user