from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from market.models import Task
# Create your views here.

def freelancer_dashboard(request):
    tasks = Task.objects.filter(awarded_to=request.user)
    return render(request, 'dashboard/freelancer.html', {'tasks': tasks})

def client_dashboard(request):
    tasks = Task.objects.filter(client=request.user)
    return render(request, 'dashboard/client.html', {'tasks': tasks})

@login_required
def client_dashboard(request):
    tasks = Task.objects.filter(client=request.user)
    return render(request, 'dashboard/client_dashboard.html', {'tasks': tasks})

@login_required
def freelancer_dashboard(request):
    open_tasks = Task.objects.filter(status='OPEN')
    my_tasks = Task.objects.filter(freelancer=request.user)

    return render(
        request,
        'dashboard/freelancer_dashboard.html',
        {
            'open_tasks': open_tasks,
            'my_tasks': my_tasks,
        }
    )

