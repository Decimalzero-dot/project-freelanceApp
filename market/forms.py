# market/forms.py (CORRECTED)
from django import forms
from .models import Task, Bid, TaskAsset

# --- Task Form (Client CRUD) ---
class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        # Note: You were missing the 'skills' field here from your model
        fields = ['title', 'description', 'budget', 'skills'] # Added 'skills'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5, 'class': 'form-control'}),
            'skills': forms.TextInput(attrs={'placeholder': 'e.g., Python, Django, REST API', 'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'budget': forms.NumberInput(attrs={'class': 'form-control'}),
        }

# --- Bid Form (Freelancer C) ---
class BidForm(forms.ModelForm):
    class Meta:
        model = Bid
        # CRITICAL: Field name must be 'message' if that is what you defined in the Bid model
        # We will use 'message' based on your last provided models.py
        fields = ['amount', 'message'] 
        widgets = {
            'message': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control'}),
        }

# --- Task Asset Form (Client C) ---
class TaskAssetForm(forms.ModelForm):
    class Meta:
        model = TaskAsset
        # FIXED: Only use fields defined in the TaskAsset model
        fields = ['file', 'description']
        widgets = {
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'description': forms.TextInput(attrs={'placeholder': 'Optional description of the file', 'class': 'form-control'}),
        }