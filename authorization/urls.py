from django.urls import path
from authorization.views import *

urlpatterns = [
    path('', Aform),
    path('registrate/', registrate),
    path('registration/', Rform),
    path('enter/', enter),
    path('account/', account),
    path('logout/', logout),
    path('register/', register)
]