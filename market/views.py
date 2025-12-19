from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Task
from .forms import TaskForm, BidForm, Bid

@login_required
def client_tasks(request):
    tasks = Task.objects.filter(client=request.user)
    return render(request, 'market/client_tasks.html', {'tasks': tasks})

@login_required
def create_task(request):
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.client = request.user
            task.save()
            return redirect('market:client_tasks')
    else:
        form = TaskForm()

    return render(request, 'market/create_task.html', {'form': form})

@login_required
def edit_task(request, pk):
    task = get_object_or_404(Task, pk=pk, client=request.user)

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            return redirect('market:client_tasks')
    else:
        form = TaskForm(instance=task)

    return render(request, 'market/edit_task.html', {'form': form})

@login_required
def delete_task(request, pk):
    task = get_object_or_404(Task, pk=pk, client=request.user)
    task.delete()
    return redirect('market:client_tasks')

@login_required
def browse_tasks(request):
    tasks = Task.objects.filter(status='OPEN')
    return render(request, 'market/browse_tasks.html', {'tasks': tasks})

@login_required
def place_bid(request, task_id):
    task = get_object_or_404(Task, id=task_id, status='OPEN')

    if request.method == 'POST':
        form = BidForm(request.POST)
        if form.is_valid():
            bid = form.save(commit=False)
            bid.task = task
            bid.freelancer = request.user
            bid.save()
            return redirect('dashboard:freelancer')
    else:
        form = BidForm()

    return render(request, 'market/place_bid.html', {'form': form, 'task': task})

@login_required
def award_freelancer(request, bid_id):
    bid = get_object_or_404(Bid, id=bid_id)
    task = bid.task

    # Only the task owner can award
    if task.client != request.user:
        return redirect('dashboard:client')

    task.freelancer = bid.freelancer
    task.status = 'AWARDED'
    task.save()

    return redirect('dashboard:client')

