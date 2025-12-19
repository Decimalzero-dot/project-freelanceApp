from django.shortcuts import render
from .models import FreelancerProfile
# Create your views here.

def freelancer_profile(request):
    profile, created = FreelancerProfile.objects.get(user=request.user)
    return render(request, 'profiles/freelancer_profile.html', {'profile': profile})

