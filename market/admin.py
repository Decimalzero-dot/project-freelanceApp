
from django.contrib import admin
from .models import Task, Bid  # Import your Task model from the same directory

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'client', 'status', 'freelancer')
    list_filter = ('status',)
    search_fields = ('title',)

admin.register(Bid)