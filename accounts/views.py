from django.views.decorators.csrf import ensure_csrf_cookie
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required 
from django.contrib import messages
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.urls import reverse_lazy
from .forms import UserRegisterForm,UserRegistrationForm,UserLoginForm,UserProfileForm


@ensure_csrf_cookie
def register(request):
    form = UserRegisterForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)

        if user.user_type == 'freelancer':
            return redirect('dashboard:freelancer')
        return redirect('dashboard:client')

    return render(request, 'accounts/register.html', {'form': form})


class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'

def register_view(request):
  
    if request.user.is_authenticated:
        return redirect('accounts:login')
    
    if request.method  == 'POST':  
        form  = UserRegistrationForm(request.POST)
        
        if form.is_valid():
            user = form.save(commit=False) 
            user.user_type = form.cleaned_data["user_type"]
            user.save() 
            login(request,user)  
            messages.success(request, f'Welcome {user.username}! Your accounts has been successfully created!')
            return redirect('accounts:login')
    else:
        form = UserRegistrationForm() 
        
    return render(request, 'accounts/register.html' , {'form' : form})

def login_view(request):
    if request.user.is_authenticated:
        if request.user.user_type == 'freelancer':
            return redirect('dashboard:freelancer')
        return redirect('dashboard:client')
    
    
    if request.method  == 'POST':  
        form  = UserLoginForm(request, data=request.POST)
        
        if form.is_valid():
           
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request,user)
                messages.success(request, f'Welcome back {username}')
                if user.user_type == 'freelancer':
                    return redirect('dashboard:freelancer')
                return redirect('dashboard:client')
    else:
        form = UserLoginForm(request) 
        
    return render(request, 'accounts/login.html' , {'form' : form})

@login_required
def logout_view(request):
    # use django inbuilt call
    logout(request)
    messages.info(request, f"You have logged out!!")
    return redirect('accounts:login')

@login_required 
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f"Profile saved successfully")
            return redirect('accounts:profile')
        else:
            form = UserProfileForm(instance=request.user)

        return render(request, 'accounts/profile.html', {'form' : form}) 

class CustomPasswordResetView(PasswordResetView):
    # interface change
    template_name = 'accounts/password_reset.html'
    email_template_name = 'accounts/password_reset_email.html'
    success_url = reverse_lazy('accounts:password_reset_done') 

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    # interface change    
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('accounts:password_reset_complete')
        
