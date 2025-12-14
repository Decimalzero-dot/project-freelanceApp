from django.db import models
from market.models import Task
# Create your models here.

class Invoice(models.Model):
    task = models.OneToOneField(Task, on_delete=models.CASCADE)
    invoice_number = models.CharField(max_length=50)
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.invoice_number
