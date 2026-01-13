from django.db import transaction
from django.utils import timezone
from .models import Offer

@transaction.atomic
def next_offer_number() -> str:
    year = timezone.now().year
    prefix = f"OFF-{year}-"
    last = (
        Offer.objects.select_for_update()
        .filter(number__startswith=prefix)
        .order_by("-number")
        .first()
    )
    if not last:
        return f"{prefix}0001"

    last_seq = int(last.number.split("-")[-1])
    return f"{prefix}{last_seq + 1:04d}"
