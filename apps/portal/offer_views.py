from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.http import HttpResponse
from apps.portal.decorators import role_required
from apps.leads.models import RFQ
from apps.docs.models import Offer
from apps.docs.services import next_offer_number
from apps.docs.pdf import build_offer_pdf
from apps.portal.forms import OfferForm, OfferLineFormSet


@login_required
@role_required("admin", "staff")
@require_http_methods(["POST"])
def offer_create_from_rfq(request, pk: int):
    rfq = get_object_or_404(RFQ, pk=pk)

    # dacă există deja
    if hasattr(rfq, "offer"):
        return redirect("portal_offer_detail", pk=rfq.offer.pk)

    offer = Offer.objects.create(
        rfq=rfq,
        number=next_offer_number(),
        customer_company=rfq.company,
        customer_contact=rfq.contact_name,
        customer_email=rfq.email,
        scope=rfq.details,
    )
    return redirect("portal_offer_detail", pk=offer.pk)

@login_required
@role_required("admin", "staff")
@require_http_methods(["GET", "POST"])
def offer_detail(request, pk: int):
    offer = get_object_or_404(Offer, pk=pk)

    if request.method == "POST":
        form = OfferForm(request.POST, instance=offer)
        formset = OfferLineFormSet(request.POST, instance=offer)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            return redirect("portal_offer_detail", pk=offer.pk)
    else:
        form = OfferForm(instance=offer)
        formset = OfferLineFormSet(instance=offer)

    return render(request, "portal/offer_detail.html", {
        "offer": offer,
        "form": form,
        "formset": formset,
    })



@login_required
@role_required("admin", "staff")
def offer_export_pdf(request, pk: int):
    offer = get_object_or_404(Offer, pk=pk)

    brand = {
        "name": "Anveg Automation",
        "email": "office@anveg.ro",
        "phone": "+40 XXX XXX XXX",
        "website": "anveg.ro",
        "logo_path": str(Path(settings.BASE_DIR) / "static" / "img" / "anveg_favicon_512x512.png"),
        "watermark": "ANVEG AUTOMATION",
    }

    pdf_bytes = build_offer_pdf(offer, brand)

    filename = f"{offer.number}.pdf"
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp

