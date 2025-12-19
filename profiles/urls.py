from django.urls import path
from .views import freelancer_profile

app_name = 'profiles'

urlpatterns = [
    path('freelancer/', freelancer_profile, name='freelancer_profile'),
    
]
