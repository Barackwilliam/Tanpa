from django.conf import settings
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.utils import timezone

from .models import SiteSettings

CACHE_KEY = "tp:site-ctx"
CACHE_SECONDS = 30  # short: each gunicorn worker keeps its own copy


def _load():
    from events.models import Event

    data = cache.get(CACHE_KEY)
    if data is None:
        next_event = (
            Event.objects.filter(is_published=True, start_date__gte=timezone.localdate())
            .only("title", "slug", "start_date", "end_date", "city", "banner")
            .order_by("start_date").first()
        )
        data = {"site": SiteSettings.load(), "next_event": next_event}
        cache.set(CACHE_KEY, data, CACHE_SECONDS)
    return data


def site(request):
    # Admin pages render several templates per request; compute once per request.
    ctx = getattr(request, "_tp_site_ctx", None)
    if ctx is None:
        data = _load()
        ev = data["next_event"]
        today = timezone.localdate()
        if ev and ev.start_date < today:
            ev = None
        ctx = {
            "site": data["site"],
            "payment_sandbox": settings.PAYMENT_SANDBOX,
            "next_event": ev,
            "next_event_days": (ev.start_date - today).days if ev else None,
        }
        request._tp_site_ctx = ctx
    return ctx


def clear_site_cache(**kwargs):
    cache.delete(CACHE_KEY)


def connect_signals():
    from events.models import Event

    for model in (SiteSettings, Event):
        post_save.connect(clear_site_cache, sender=model, dispatch_uid=f"tp-site-{model.__name__}-save")
        post_delete.connect(clear_site_cache, sender=model, dispatch_uid=f"tp-site-{model.__name__}-del")
