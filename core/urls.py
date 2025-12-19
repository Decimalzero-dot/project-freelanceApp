from django.urls import path, include
from .views import home
from . import views

app_name = 'core'

urlpatterns = [
    path('', home, name='home'),
    path("payments/", include("payments.urls")),
]
