"""Official TANPA contacts from the governance document (only fills empty fields)."""

from django.db import migrations


def fill(apps, schema_editor):
    SiteSettings = apps.get_model("core", "SiteSettings")
    s, _ = SiteSettings.objects.get_or_create(pk=1)
    changed = []
    if not s.email.strip():
        s.email = "info.tanpahq@gmail.com"
        changed.append("email")
    if not s.po_box.strip():
        s.po_box = "P.O. Box 45539, Dar es Salaam"
        changed.append("po_box")
    if changed:
        s.save(update_fields=changed)


class Migration(migrations.Migration):
    dependencies = [("core", "0002_vision_mission_values")]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
