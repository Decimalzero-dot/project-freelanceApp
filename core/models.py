from django.db import models
from django.conf import settings

# Create your models here.
class Client(models.Model):
    # FIX: Use the string reference 'settings.AUTH_USER_MODEL'
    freelancer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE) 
    
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True) 
    phone_number = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return self.name

# --- 1. The Client Model (The person/company being billed) ---


# --- 2. The Invoice Model (The billable item) ---
class Invoice(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending Payment'),
        ('PAID', 'Paid'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, default="Service Fee")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    
    # M-Pesa tracking field
    mpesa_receipt_number = models.CharField(max_length=50, blank=True, null=True) 
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"INV-{self.pk} ({self.client.name})"
    
    