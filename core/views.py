from django.shortcuts import redirect, render

def home(request):
    if request.user.is_authenticated:
        if request.user.user_type == 'freelancer':
            return redirect('dashboard:freelancer')
        return redirect('dashboard:client')

    return render(request, 'core/home.html')
