"""5th conference: fee table (from the official poster), early-rate deadline and invitation video.

Only fills what is still empty, so anything changed in the admin is kept. A failed video upload
never blocks the deploy.
"""

import logging
from datetime import date
from pathlib import Path

from django.core.files import File
from django.db import migrations

logger = logging.getLogger(__name__)
SLUG = "5th-international-anaesthesia-scientific-conference-agm"
VIDEO = Path(__file__).resolve().parent.parent / "promo" / "tanpa-conference-2027.mp4"

# category, early, late, currency, members_only
FEES = [
    ("TANPA Members", 180000, 200000, "TZS", True),
    ("Non-TANPA Members", 220000, 250000, "TZS", False),
    ("Anaesthesiologists", 250000, 300000, "TZS", False),
    ("International Delegates", 250, None, "USD", False),
    ("Anaesthesia Students", 100000, 150000, "TZS", False),
    ("MD & Others", 250000, 300000, "TZS", False),
]


def fill(apps, schema_editor):
    Event = apps.get_model("events", "Event")
    EventFee = apps.get_model("events", "EventFee")
    e = Event.objects.filter(slug=SLUG).first()
    if e is None:
        return
    if e.early_until is None:
        e.early_until = date(2027, 4, 30)  # late registration 1–7 May 2027
        e.save(update_fields=["early_until"])
    if not EventFee.objects.filter(event=e).exists():
        EventFee.objects.bulk_create([
            EventFee(event=e, category=c, early_fee=early, late_fee=late, currency=cur, members_only=mo, order=i * 10)
            for i, (c, early, late, cur, mo) in enumerate(FEES, start=1)
        ])
    if not e.promo_video and VIDEO.exists():
        try:
            with VIDEO.open("rb") as fh:
                e.promo_video.save("tanpa-conference-2027.mp4", File(fh), save=True)
        except Exception:
            logger.exception("Could not upload the conference video")


class Migration(migrations.Migration):
    dependencies = [("events", "0002_poster_video_fee_table")]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
