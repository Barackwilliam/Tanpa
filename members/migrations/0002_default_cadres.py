"""TANPA's three member cadres (adds any that are missing; never deletes)."""

from django.db import migrations

CADRES = ["Nurse", "Clinical Officer", "Assistant Medical Officer"]


def add(apps, schema_editor):
    Cadre = apps.get_model("members", "Cadre")
    for order, name in enumerate(CADRES, start=1):
        if not Cadre.objects.filter(name__iexact=name).exists():
            Cadre.objects.create(name=name, order=order, is_active=True)


class Migration(migrations.Migration):
    dependencies = [("members", "0001_initial")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
