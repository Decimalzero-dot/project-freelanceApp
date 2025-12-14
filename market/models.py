from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class Task(models.Model):
    STATUS_CHOICES = (
        ('OPEN', 'Open'),
        ('AWARDED', 'Awarded'),
        ('PAID', 'Paid'),
        ('COMPLETED', 'Completed'),
    )

    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posted_tasks')
    freelancer = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='awarded_tasks'
    )

    title = models.CharField(max_length=200)
    description = models.TextField()
    budget = models.DecimalField(max_digits=10, decimal_places=2)
    skills = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Bid(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='bids')
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class TaskAsset(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='assets')
    file = models.FileField(upload_to='task_assets/') # Requires a media configuration
    description = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Asset for {self.task.title}"
class Bid(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='bids')
    freelancer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.freelancer} → {self.task}"
