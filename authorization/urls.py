from django.urls import path
from authorization.views import *

urlpatterns = [
    path('', Aform),
    path('registrate/', registrate),
    path('registration/', Rform),
    path('enter/', enter),
    path('account/', account),
    path('account/update/', update),
    path('account/zapis/', zapis),
    path('logout/', logout),
    path('register/', register),
    path('create_appointment/', create_appointment)
]