from django import forms
from .models import RFQ

INDUSTRIES = [
    ("Automotive", "Automotive"),
    ("Food & Beverage", "Food & Beverage"),
    ("Logistică", "Logistică"),
    ("Metal", "Metal"),
    ("Packaging", "Packaging"),
    ("Plastice", "Plastice"),
]

SERVICES = [
    ("Automatizări industriale", "Automatizări industriale"),
    ("Mentenanță", "Mentenanță"),
    ("Retrofit", "Retrofit"),
    ("Vânzări echipamente", "Vânzări echipamente"),
    ("RPA", "RPA"),
]

class RFQForm(forms.ModelForm):
    industry = forms.ChoiceField(choices=INDUSTRIES)
    service = forms.ChoiceField(choices=SERVICES)

    class Meta:
        model = RFQ
        fields = ["company", "contact_name", "email", "phone", "industry", "service", "details"]
        widgets = {
            "details": forms.Textarea(attrs={"rows": 5}),
        }
