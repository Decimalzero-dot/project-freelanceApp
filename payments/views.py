import requests 
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse 
from django.urls import reverse # <<<<<<<<<<<< CORRECTED IMPORT
from .models import MpesaTransaction
from market.models import Task 
import base64
from datetime import datetime
from django.contrib.auth.decorators import login_required
import json
from django.core.mail import send_mail
import os
from dotenv import load_dotenv


load_dotenv() 

# --- Configuration (Make sure these are set in your .env file) ---
SHORTCODE = os.getenv('SHORTCODE')
PASSKEY = os.getenv('PASSKEY')
BASE_URL = os.getenv('BASE_URL') # e.g., https://sandbox.safaricom.co.ke
CONSUMER_KEY = os.getenv('CONSUMER_KEY')
CONSUMER_SECRET = os.getenv('CONSUMER_SECRET')
# This should be your public HTTPS URL base (e.g., https://yourapp.ngrok.io/)
CALLBACK_URL_BASE = os.getenv('CALLBACK_URL_BASE') 

# Helper: generates the M-Pesa password (OnlinePasskey)
class MpesaPassword:
    @staticmethod
    def generate_security_credential(timestamp):
        data_to_encode = SHORTCODE + PASSKEY + timestamp
        return base64.b64encode(data_to_encode.encode()).decode()

# Helper: fetches the access token
def generate_access_token():
    auth_url = f'{BASE_URL}/oauth/v1/generate?grant_type=client_credentials'
    response = requests.get(auth_url, auth=(CONSUMER_KEY, CONSUMER_SECRET))
    return response.json().get('access_token')

# STK Push Initiation View
@csrf_exempt
def stk_push(request, task_pk):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=400)

    task = get_object_or_404(Task, pk=task_pk)

    # 🔒 HARD LOCK: prevent double payment
    if task.status == 'PAID':
        return JsonResponse({'error': 'Task already paid'}, status=400)

    if task.status != 'AWARDED':
        return JsonResponse({'error': 'Task not awarded'}, status=400)

    client_phone = request.POST.get('phone_number')
    amount = int(task.budget)

    # 1️⃣ Generate credentials
    access_token = generate_access_token()
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password = MpesaPassword.generate_security_credential(timestamp)

    stk_url = f'{BASE_URL}/mpesa/stkpush/v1/processrequest'
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }

    payload = {
        "BusinessShortCode": SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": client_phone,
        "PartyB": SHORTCODE,
        "PhoneNumber": client_phone,
        "CallBackURL": f"{CALLBACK_URL_BASE}payments/callback/",
        "AccountReference": f"TASK-{task.id}",
        "TransactionDesc": f"Payment for Task {task.title}"
    }

    # 2️⃣ Call Daraja FIRST
    response = requests.post(stk_url, json=payload, headers=headers)
    response_data = response.json()

    checkout_request_id = response_data.get('CheckoutRequestID')
    merchant_request_id = response_data.get('MerchantRequestID')

    if not checkout_request_id:
        return JsonResponse({
            'error': 'Failed to initiate STK Push',
            'details': response_data
        }, status=400)

    # 3️⃣ NOW create the transaction (SAFE)
    transaction = MpesaTransaction.objects.create(
        task=task,
        phone_number=client_phone,
        amount=amount,
        status='PENDING',
        checkout_request_id=checkout_request_id,
        merchant_request_id=merchant_request_id,
        description=response_data.get('ResponseDescription', 'STK Push Sent')
    )

    return redirect(
        'payments:waiting_page',
        checkout_request_id=checkout_request_id
    )

# Callback URL View (Asynchronous)
@csrf_exempt
def callback(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            stk_callback = data.get('Body', {}).get('stkCallback', {})
            result_code = stk_callback.get('ResultCode')
            
            checkout_request_id = stk_callback.get('CheckoutRequestID')
            
            if checkout_request_id:
                transaction = MpesaTransaction.objects.filter(checkout_request_id=checkout_request_id).first()
                
                if transaction and transaction.task:
                    if result_code == 0: # Success
                        # Extract data
                        callback_metadata = stk_callback.get('CallbackMetadata', {}).get('Item', [])
                        receipt_number = next((item.get('Value') for item in callback_metadata if item.get('Name') == 'MpesaReceiptNumber'), None)
                        transaction_date_str = next((item.get('Value') for item in callback_metadata if item.get('Name') == 'TransactionDate'), None)
                        transaction_date = datetime.strptime(str(transaction_date_str), '%Y%m%d%H%M%S') if transaction_date_str else None

                        # Update MpesaTransaction
                        transaction.mpesa_receipt_number = receipt_number
                        transaction.transaction_date = transaction_date
                        transaction.status = "SUCCESS"
                        transaction.description = "Payment Successful"
                        transaction.save()
                        
                        # CRUCIAL: Update the Task status
                        task = transaction.task
                        task.status = 'PAID'
                        task.mpesa_receipt_number = receipt_number
                        task.save()

                    elif result_code == 1032: # Cancelled
                        transaction.status = "CANCELLED"
                        transaction.description = "Transaction Cancelled by User"
                        transaction.save()
                    else: # Other failures
                        transaction.status = "FAILED"
                        transaction.description = stk_callback.get('ResultDesc', 'Payment Failed')
                        transaction.save()
            
            # M-Pesa expects a 200 OK response with a specific payload
            return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback received and processed"}, status=200)

        except Exception as e:
            # Always return 200 to M-Pesa, but log error internally
            print(f"Error processing callback: {e}")
            return JsonResponse({"ResultCode": 1, "ResultDesc": "Internal error processing callback"}, status=200)

    return JsonResponse({"error": "Invalid request method"}, status=400)

# Utility Views for Status Check and Redirection
def waiting_page(request, checkout_request_id):
    transaction = get_object_or_404(MpesaTransaction, checkout_request_id=checkout_request_id)
    return render(request, 'payments/waiting.html',{'transaction': transaction})

def check_status(request, checkout_request_id):
    transaction = MpesaTransaction.objects.filter(checkout_request_id=checkout_request_id).first()
    if not transaction:
        return JsonResponse({"status": "failed", "message": "Transaction not found"}, status=404)

    if transaction.status == "SUCCESS":
        return JsonResponse({"status": "Success", "redirect_url": reverse("payments:payment_success")}, status=200)
    elif transaction.status == "FAILED":
        return JsonResponse({"status": "Failed", "redirect_url": reverse("payments:payment_failed")}, status=200)
    elif transaction.status == "CANCELLED":
        return JsonResponse({"status": "Cancelled", "redirect_url": reverse("payments:payment_cancelled")}, status=200)
    else:
        # PENDING
        return JsonResponse({"status": "Pending", "message": "Transaction still being processed."}, status=200)

def payment_success(request):
    return render(request,"payments/payment_success.html")

def payment_failed(request):
    return render(request,"payments/payment_failed.html")

def payment_cancelled(request):
    return render(request,"payments/payment_cancelled.html")


@login_required
def payment_history(request):
    user = request.user

    # CLIENT: payments for tasks they posted
    if user.user_type == 'client':
        transactions = MpesaTransaction.objects.filter(
            task__client=user
        ).order_by('-date_created')

    # FREELANCER: payments for tasks awarded to them
    elif user.user_type == 'freelancer':
        transactions = MpesaTransaction.objects.filter(
            task__awarded_freelancer=user
        ).order_by('-date_created')

    else:
        transactions = MpesaTransaction.objects.none()

    return render(request, 'payments/payment_history.html', {
        'transactions': transactions
    })
