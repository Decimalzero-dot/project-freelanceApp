from django.contrib import admin
from .models import MpesaTransaction # <--- CORRECTED MODEL NAME

# Register the model with a custom admin class for better viewing
@admin.register(MpesaTransaction)
class MpesaTransactionAdmin(admin.ModelAdmin):
    list_display = (
        'task', 'amount', 'phone_number', 
        'status', 'mpesa_receipt_number', 'date_created'
    )
    list_filter = ('status', 'date_created')
    search_fields = ('mpesa_receipt_number', 'phone_number', 'description')
    readonly_fields = (
        'checkout_request_id', 'merchant_request_id', 
        'mpesa_receipt_number', 'date_created', 'transaction_date'
    )

    # Prevent staff from editing the transaction records
    def has_change_permission(self, request, obj=None):
        return False

