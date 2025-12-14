from django.urls import path
from .views import freelancer_dashboard, client_dashboard

app_name = 'dashboard'

urlpatterns = [
    path('freelancer/', freelancer_dashboard, name='freelancer'),
    path('client/', client_dashboard, name='client'),
]
