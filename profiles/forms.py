from django import forms
from .models import FreelancerProfile, Skill

class FreelancerProfileForm(forms.ModelForm):
    # Overriding the default widget for ManyToManyField (Skills)
    # This renders skills as a list of checkboxes instead of a multi-select box
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Your Skills"
    )

    class Meta:
        model = FreelancerProfile
        fields = ['bio', 'skills', 'tier', 'mpesa_phone_number', 'portfolio_link']
        # You can add custom styling attributes here if needed
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
        }

# Note: You should pre-populate the Skill table in your database 
# (e.g., via the Admin site or a data migration) 
# with values like "Graphic Designer," "Web Developer," etc.