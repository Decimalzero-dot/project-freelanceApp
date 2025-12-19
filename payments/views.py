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
from .models import FreelancerPayout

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
    response = requests.get(
        auth_url,
          auth=(CONSUMER_KEY, CONSUMER_SECRET),
    timeout = 15
    )
    if response.status_code != 200:
        raise Exception(f"Token error: {response.text}")

    data = response.json()
    token = data.get('access_token')

    if not token:
        raise Exception("No access token returned")
    return response.json().get('access_token')

def format_phone(phone):
    phone = phone.strip()

    if phone.startswith('0'):
        phone = '254' + phone[1:]
    elif phone.startswith('+'):
        phone = phone[1:]

    return phone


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
    client_phone = format_phone(client_phone)
    amount = int(task.budget)

    # 1️⃣ Generate credentials
    try:
        access_token = generate_access_token()
    except Exception as e:
        return JsonResponse({
            "error": "Failed to generate access token",
            "details": str(e)
        }, status=500)
    
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password = MpesaPassword.generate_security_credential(timestamp)

    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    stk_url = f'{BASE_URL}/mpesa/stkpush/v1/processrequest'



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
    try:
        response = requests.post(stk_url,json=payload, headers=headers, timeout=15)
    except requests.exceptions.RequestException as e:
        return JsonResponse({
            "error": "Unable to connect to Safaricom",
            "details": str(e)
        },status=503)    
    
    print("STATUS:", response.status_code)
    print("TEXT:", response.text)

    try:
        response_data = response.json()
    except ValueError:
        return JsonResponse({
        "error": "NOn-JSON response from safaricom ",
        "raw": response.text
    }, status=500)


    
    if response_data.get('ResponseCode') != '0':
        return JsonResponse({
            'error': 'STK Push rejected',
            'details': response_data
        }, status=400)

    # 3️⃣ NOW create the transaction (SAFE)
    transaction = MpesaTransaction.objects.create(
        task=task,
        phone_number=client_phone,
        amount=amount,
        status='PENDING',
        checkout_request_id=response_data['CheckoutRequestID'],
        merchant_request_id=response_data['MerchantRequestID'],
        description=response_data.get('ResponseDescription')
    )

    return redirect(
        'payments:waiting_page',
        checkout_request_id=transaction.checkout_request_id
    )

# Callback URL View (Asynchronous)

@csrf_exempt
def callback(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
        stk_callback = data['Body']['stkCallback']

        checkout_id = stk_callback['CheckoutRequestID']
        result_code = stk_callback['ResultCode']

        transaction = MpesaTransaction.objects.filter(
            checkout_request_id=checkout_id
        ).first()

        if not transaction:
            return JsonResponse({"ResultCode": 0, "ResultDesc": "Transaction not found"})

        if result_code == 0:
            items = stk_callback['CallbackMetadata']['Item']
            receipt = next(i['Value'] for i in items if i['Name'] == 'MpesaReceiptNumber')
            date = next(i['Value'] for i in items if i['Name'] == 'TransactionDate')

            transaction.status = 'SUCCESS'
            transaction.mpesa_receipt_number = receipt
            transaction.transaction_date = datetime.strptime(str(date), '%Y%m%d%H%M%S')
            transaction.save()

            task = transaction.task
            task.status = 'PAID'
            task.save()

        elif result_code == 1032:
            transaction.status = 'CANCELLED'
            transaction.save()
        else:
            transaction.status = 'FAILED'
            transaction.save()

        return JsonResponse({"ResultCode": 0, "ResultDesc": "OK"})

    except Exception as e:
        print("❌ CALLBACK ERROR:", e)
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Error"})

   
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
    if request.user.is_authenticated and request.user.user_type == 'client':
        return redirect('market:client_task')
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


@login_required
def request_withdrawal(request):
    if request.user.user_type != 'freelancer':
        return HttpResponse("Unauthorized", status=403)

    if request.method == 'POST':
        phone = request.POST.get('phone_number')
        amount = request.POST.get('amount')

        payout = FreelancerPayout.objects.create(
            freelancer=request.user,
            phone_number=phone,
            amount=amount,
            status='PENDING'
        )

        # 🔔 STUB: Simulate successful B2C
        payout.status = 'PAID'
        payout.reference = f"B2C-{payout.id}"
        payout.save()

        return redirect('payments:payment_history')

    return render(request, 'payments/request_withdrawal.html')
