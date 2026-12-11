"""5th conference details and TANPA's bank account, from the official conference poster.

Fills only empty fields, so anything already edited in the admin is kept.
"""

from django.db import migrations

SLUG = "5th-international-anaesthesia-scientific-conference-agm"
THEME = "Advancing Obstetric and Critical Care Anaesthesia for Improved Maternal and Surgical Outcomes."
SUMMARY = "International Anaesthesia Conference & 5th Annual General Meeting, 5–7 May 2027, Dar es Salaam."
DESCRIPTION = """Workshop topics:
• Safe Obstetric Anaesthesia
• Mechanical Ventilation
• Airway Management
• Lifebox Pulse Oximetry
• Regional Anaesthesia"""


def fill(apps, schema_editor):
    SiteSettings = apps.get_model("core", "SiteSettings")
    s = SiteSettings.objects.first() or SiteSettings.objects.create()
    for field, value in (("bank_name", "NMB PLC"), ("bank_account_number", "33710016790"),
                         ("bank_account_name", "Tanzania Association of Non-Physician Anaesthetists")):
        if not (getattr(s, field) or "").strip():
            setattr(s, field, value)
    s.save()

    Event = apps.get_model("events", "Event")
    e = Event.objects.filter(slug=SLUG).first()
    if e is None:
        return
    for field, value in (("theme", THEME), ("summary", SUMMARY), ("description", DESCRIPTION)):
        if not (getattr(e, field) or "").strip():
            setattr(e, field, value)
    if e.member_fee is None:
        e.member_fee = 180000  # early registration (until 30 April 2027)
    if e.non_member_fee is None:
        e.non_member_fee = 220000
    e.save()


class Migration(migrations.Migration):
    dependencies = [("core", "0007_leaders"), ("events", "0001_initial")]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
