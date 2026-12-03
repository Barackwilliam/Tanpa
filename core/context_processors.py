from django.conf import settings
from django.utils import timezone

from .models import SiteSettings


def site(request):
    from events.models import Event

    today = timezone.localdate()
    next_event = (
        Event.objects.filter(is_published=True, start_date__gte=today)
        .only("title", "slug", "start_date", "end_date", "city", "banner")
        .order_by("start_date").first()
    )
    return {
        "site": SiteSettings.load(),
        "payment_sandbox": settings.PAYMENT_SANDBOX,
        "next_event": next_event,
        "next_event_days": (next_event.start_date - today).days if next_event else None,
    }
