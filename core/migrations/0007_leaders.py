"""TANPA leadership (names, positions and photos supplied by TANPA, December 2026).

Adds a leader only if nobody with that name exists yet, so edits and deletions made in the
admin are kept. A failed photo upload never blocks the deploy: the leader is saved without it.
"""

import logging
from pathlib import Path

from django.core.files import File
from django.db import migrations

logger = logging.getLogger(__name__)
PHOTOS = Path(__file__).resolve().parent.parent / "leader_photos"

LEADERS = [
    ("Ambassador Dr. Mpoki Ulisubisya", "Patron", "mpoki-ulisubisya"),
    ("Julia Mahemba", "President", "julia-mahemba"),
    ("Ekwabi Masuruli", "Vice President", "ekwabi-masuruli"),
    ("Geoffrey Osumba", "Deputy General Secretary", "geoffrey-osumba"),
    ("Happy Nyoni", "Treasurer", "happy-nyoni"),
    ("Daniel Obure", "Assistant Treasurer", "daniel-obure"),
    ("Astone William", "Publicity Secretary", "astone-william"),
    ("Oscar Kilengule", "Deputy Publicity Secretary", "oscar-kilengule"),
]


def add_leaders(apps, schema_editor):
    Leader = apps.get_model("core", "Leader")
    for order, (name, position, slug) in enumerate(LEADERS, start=1):
        if Leader.objects.filter(name__iexact=name).exists():
            continue
        leader = Leader.objects.create(name=name, position=position, order=order * 10)
        path = PHOTOS / f"{slug}.jpg"
        if not path.exists():
            continue
        try:
            with path.open("rb") as fh:
                leader.photo.save(f"{slug}.jpg", File(fh), save=True)
        except Exception:  # storage down: keep the leader, add the photo later in the admin
            logger.exception("Could not upload photo for %s", name)


class Migration(migrations.Migration):
    dependencies = [("core", "0006_official_profile")]
    operations = [migrations.RunPython(add_leaders, migrations.RunPython.noop)]
