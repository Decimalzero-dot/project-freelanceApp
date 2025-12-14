from django.shortcuts import render
from .models import Invoice
# Create your views here.

def invoice_detail(request, invoice_id):
    invoice = Invoice.objects.get(id=invoice_id)
    return render(request, 'invoices/detail.html', {'invoice': invoice})
