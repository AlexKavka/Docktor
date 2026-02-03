from django.utils.deprecation import MiddlewareMixin
from authorization.mock import find_user_by_email
class AuthMiddleware(MiddlewareMixin):

    def process_request(self, request):
        request.user = None

        if request.session and not request.session.is_empty():
            user_email = request.session.get('email')
            if user_email:
                user = find_user_by_email(user_email)
                if user:
                    request.user = user