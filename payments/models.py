from django.db import models
from django.conf import settings

# Import the Task model from the market app
from market.models import Task 

class MpesaTransaction(models.Model): # Renamed for clarity in M-Pesa context
    STATUS_CHOICES = (
        ('PENDING', 'Pending Confirmation'),
        ('SUCCESS', 'Successful'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'cancelled'),

    )

    # --- Marketplace Link ---
    # Link to the Task being paid for (Crucial for status update)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='payments', null=True, blank=True)
    
    # --- M-Pesa Tracking IDs (From STK Push Request/Callback) ---
    merchant_request_id = models.CharField(max_length=100, help_text="ID from M-Pesa for tracking.", null=True, blank=True)
    checkout_request_id = models.CharField(max_length=100, help_text="ID used to track the push initiation.", unique=True)
    mpesa_receipt_number = models.CharField(max_length=100, help_text="The T-ID confirmed by M-Pesa on success.", null=True, blank=True)
    
    # --- Transaction Details ---
    phone_number = models.CharField(max_length=15) # Client's phone number
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Status tracking
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='PENDING')
    
    # Optional metadata (useful for debugging callbacks)
    description = models.TextField(blank=True, null=True)
    
    # Timestamps
    # Time the transaction was initiated/confirmed by M-Pesa
    transaction_date = models.DateTimeField(null=True, blank=True) 
    # Time the record was created in the database
    date_created = models.DateTimeField(auto_now_add=True) 
    
    # We can remove email and name if the necessary data is already on the User model
    # but keeping them doesn't hurt.

    def __str__(self):
        return f"Payment for Task {self.task.id if self.task else 'N/A'} - Status: {self.status}"

class FreelancerPayout(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
    )

    freelancer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='payouts'
    )

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    phone_number = models.CharField(max_length=15)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    reference = models.CharField(max_length=100, blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payout to {self.freelancer.username} - {self.status}"
