"""General Secretary (Katibu), supplied by TANPA. Added only if not already in the admin."""

import logging
from pathlib import Path

from django.core.files import File
from django.db import migrations

logger = logging.getLogger(__name__)
PHOTO = Path(__file__).resolve().parent.parent / "leader_photos" / "prosper-protas.jpg"


def add(apps, schema_editor):
    Leader = apps.get_model("core", "Leader")
    if Leader.objects.filter(name__iexact="Prosper Protas").exists():
        return
    leader = Leader.objects.create(name="Prosper Protas", position="General Secretary", order=35)
    try:
        with PHOTO.open("rb") as fh:
            leader.photo.save("prosper-protas.jpg", File(fh), save=True)
    except Exception:
        logger.exception("Could not upload photo for Prosper Protas")


class Migration(migrations.Migration):
    dependencies = [("core", "0008_conference_poster_details")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
