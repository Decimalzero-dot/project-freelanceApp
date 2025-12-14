from django.urls import path
from .views import invoice_detail

app_name = 'invoices'

urlpatterns = [
    path('<int:invoice_id>/', invoice_detail, name='detail'),
]
