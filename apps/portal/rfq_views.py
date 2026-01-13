from datetime import datetime, time

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_http_methods
from openpyxl import Workbook

from apps.leads.models import RFQ, RFQAttachment
from apps.portal.decorators import role_required

# preview generator (PDF/VIDEO/IMAGE)
from apps.leads.previews import generate_attachment_preview


@login_required
@role_required("admin", "staff")
def rfq_list(request):
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()
    start = request.GET.get("start", "").strip()  # YYYY-MM-DD
    end = request.GET.get("end", "").strip()      # YYYY-MM-DD

    qs = RFQ.objects.all().order_by("-created_at")

    if status:
        qs = qs.filter(status=status)

    if q:
        qs = qs.filter(
            Q(company__icontains=q) |
            Q(contact_name__icontains=q) |
            Q(email__icontains=q) |
            Q(phone__icontains=q) |
            Q(details__icontains=q)
        )

    sd = parse_date(start) if start else None
    ed = parse_date(end) if end else None
    if sd:
        qs = qs.filter(created_at__gte=datetime.combine(sd, time.min))
    if ed:
        qs = qs.filter(created_at__lte=datetime.combine(ed, time.max))

    return render(request, "portal/rfq_list.html", {
        "rfqs": qs,
        "status": status,
        "q": q,
        "start": start,
        "end": end,
        "status_choices": RFQ.Status.choices,
    })


@login_required
@role_required("admin", "staff")
def rfq_detail(request, pk: int):
    rfq = get_object_or_404(RFQ, pk=pk)
    return render(request, "portal/rfq_detail.html", {
        "rfq": rfq,
        "status_choices": RFQ.Status.choices
    })


@login_required
@role_required("admin", "staff")
@require_http_methods(["POST"])
def rfq_update_status(request, pk: int):
    rfq = get_object_or_404(RFQ, pk=pk)
    new_status = request.POST.get("status", "").strip()

    valid_statuses = {c[0] for c in RFQ.Status.choices}
    if new_status in valid_statuses:
        rfq.status = new_status
        rfq.save(update_fields=["status"])

    return redirect("portal_rfq_detail", pk=rfq.pk)


@login_required
@role_required("admin", "staff")
@require_http_methods(["POST"])
def rfq_upload_attachments(request, pk: int):
    rfq = get_object_or_404(RFQ, pk=pk)

    files = request.FILES.getlist("files")
    created = []

    for f in files:
        att = RFQAttachment.objects.create(
            rfq=rfq,
            file=f,
            original_name=getattr(f, "name", "")[:255],
            content_type=getattr(f, "content_type", "")[:120],
            size=getattr(f, "size", 0) or 0,
        )

        # Generate preview (image/pdf/video) - do not block upload if it fails
        try:
            generate_attachment_preview(att)
        except Exception:
            pass

        created.append({
            "id": att.id,
            "name": att.original_name,
            "url": att.file.url,
            "preview_url": att.preview_image.url if att.preview_image else "",
            "content_type": att.content_type,
            "size": att.size,
        })

    return JsonResponse({"ok": True, "created": created})


@login_required
@role_required("admin", "staff")
def rfq_export_excel(request):
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()
    start = request.GET.get("start", "").strip()
    end = request.GET.get("end", "").strip()

    qs = RFQ.objects.all().order_by("-created_at")

    if status:
        qs = qs.filter(status=status)

    if q:
        qs = qs.filter(
            Q(company__icontains=q) |
            Q(contact_name__icontains=q) |
            Q(email__icontains=q) |
            Q(phone__icontains=q) |
            Q(details__icontains=q)
        )

    sd = parse_date(start) if start else None
    ed = parse_date(end) if end else None
    if sd:
        qs = qs.filter(created_at__gte=datetime.combine(sd, time.min))
    if ed:
        qs = qs.filter(created_at__lte=datetime.combine(ed, time.max))

    wb = Workbook()
    ws = wb.active
    ws.title = "RFQ"

    ws.append([
        "ID", "Data", "Companie", "Contact", "Email", "Telefon",
        "Industrie", "Serviciu", "Status", "Detalii"
    ])

    for r in qs:
        ws.append([
            r.id,
            r.created_at.strftime("%Y-%m-%d %H:%M"),
            r.company,
            r.contact_name,
            r.email,
            r.phone,
            r.industry,
            r.service,
            r.get_status_display(),
            r.details,
        ])

    filename = "rfq_export.xlsx"
    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(resp)
    return resp
