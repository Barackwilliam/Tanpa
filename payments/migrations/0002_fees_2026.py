"""Official fees: entry fee TZS 20,000 and annual subscription TZS 50,000 (2026).
Only created when no fee schedule exists for 2026, so admin edits are kept."""

from django.db import migrations


def add(apps, schema_editor):
    FeeSchedule = apps.get_model("payments", "FeeSchedule")
    if not FeeSchedule.objects.filter(year=2026).exists():
        FeeSchedule.objects.create(year=2026, entry_fee=20000, annual_fee=50000)


class Migration(migrations.Migration):
    dependencies = [("payments", "0001_initial")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
