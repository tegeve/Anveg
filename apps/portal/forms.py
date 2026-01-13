from django import forms
from django.forms import inlineformset_factory
from apps.docs.models import Offer, OfferLine

class OfferForm(forms.ModelForm):
    class Meta:
        model = Offer
        fields = [
            "title", "customer_company", "customer_contact", "customer_email",
            "currency", "vat_rate",
            "timeline", "warranty", "payment_terms",
            "scope", "assumptions",
            "status",
        ]

class OfferLineForm(forms.ModelForm):
    class Meta:
        model = OfferLine
        fields = ["position", "title", "description", "quantity", "unit", "unit_price"]

OfferLineFormSet = inlineformset_factory(
    Offer,
    OfferLine,
    form=OfferLineForm,
    extra=1,
    can_delete=True
)
