from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    # 1. Initiation (Triggered by the client hitting 'Pay Now')
    path('stk-push/<int:task_pk>/', views.stk_push, name='mpesa_stk_push'),
    
    # 2. Callback URL (Receives asynchronous response from M-Pesa)
    path('callback/', views.callback, name='mpesa_callback'),
    
    # 3. Status Polling and Redirection
    path('waiting/<str:checkout_request_id>/', views.waiting_page, name='waiting_page'),
    path('check-status/<str:checkout_request_id>/', views.check_status, name='check_status'),

    # 4. Final Result Pages
    path('success/', views.payment_success, name='payment_success'),
    path('failed/', views.payment_failed, name='payment_failed'),
    path('cancelled/', views.payment_cancelled, name='payment_cancelled'),
    path('history/', views.payment_history, name='payment_history'),
    path('withdraw/', views.request_withdrawal, name='withdraw'),

]