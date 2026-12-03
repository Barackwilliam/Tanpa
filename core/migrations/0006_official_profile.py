"""TANPA official profile (History & Profile PDF, Governance organogram, founders list).

Vision and mission are replaced only if they still hold the earlier wording (or are empty);
every other field is filled only when empty, so edits made in the admin are kept.
"""

from datetime import date

from django.db import migrations

OLD_VISION = (
    "Advancing safe, equitable and high-quality anaesthesia and perioperative care "
    "in Tanzania and beyond."
)
OLD_MISSION = (
    "Strengthening anaesthesia professionals through education, research, advocacy, "
    "leadership and strategic partnerships to improve patient safety and quality of care."
)
VISION = (
    "To become a leading professional association in Africa, recognized for excellence in "
    "anaesthesia practice, professional development, patient safety, and quality perioperative care."
)
MISSION = (
    "To unite, represent, empower, and advance non-physician anaesthesia professionals through "
    "continuous professional development, advocacy, research, collaboration, and promotion of safe, "
    "accessible, and quality anaesthesia services for all patients in Tanzania."
)
ABOUT = """The Tanzania Association of Non-Physician Anaesthetists (TANPA) is a professional association established to unite, represent, empower, and promote the professional development of non-physician anaesthesia providers in Tanzania.

The TANPA movement officially began on 12th December 2018, when 17 founding members came together with a common vision of establishing a professional organization that would bring together non-physician anaesthesia professionals across the country.

The founders recognized the need for professional unity, advocacy, continuous professional development, improved standards of anaesthesia practice, and stronger collaboration with healthcare stakeholders to improve the quality and safety of anaesthesia services in Tanzania.

Following several years of preparations, consultations, and organizational development, TANPA was officially registered in June 2022, marking a significant milestone in its institutional development and professional recognition.

Since its establishment, TANPA has continued to grow through professional engagement, scientific conferences, educational activities, advocacy, and partnerships with national and international stakeholders."""
COMMITMENTS = "\n".join([
    "Strengthening the professional capacity and competence of non-physician anaesthesia providers.",
    "Advocating for professional recognition and improved working environments.",
    "Promoting quality anaesthesia education, training, and continuous professional development.",
    "Supporting maternal, neonatal, surgical, and critical care services.",
    "Encouraging research, innovation, and evidence-based clinical practice.",
    "Strengthening national and international professional partnerships.",
    "Promoting patient-centred and safe anaesthesia care.",
    "Contributing to improved maternal and surgical outcomes throughout Tanzania.",
])
MOTTO = "Professional Unity – Safe Anaesthesia – Better Surgical Outcomes."
MILESTONES = "\n".join([
    "April 2023 | 1st International Anaesthesia Scientific Conference | Mwanza, Tanzania",
    "April 2024 | 2nd International Anaesthesia Scientific Conference | Dodoma, Tanzania",
    "April 2025 | 3rd International Anaesthesia Scientific Conference | Arusha, Tanzania",
    "April 2026 | 4th International Anaesthesia Scientific Conference | Dodoma, Tanzania",
    "5–7 May 2027 | 5th International Anaesthesia Scientific Conference and 5th AGM | "
    "Millennium Tower-1 (PSSF Conference Hall), Dar es Salaam, Tanzania",
])
FOUNDERS = "\n".join([
    "Julia Mahemba", "Ekwabi Masuruli", "Prosper Protas", "Happy Nyoni", "Nyakitogoro Mugendi",
    "Devotha Munis", "Elkana Nelson", "Agutu Ogonga", "Joseph Johnson", "Joyce Ntulo", "Protas Soko",
    "Adam Leyna", "Deusdedit Kabakaki", "Prosper Massawe", "Paki Kasekenya", "Steven Mbata",
    "Jackson Mbegete",
])
FOUNDING_NOTE = (
    "First meeting held on 12 December 2018 to establish the association for Assistant Medical "
    "Officers (Anaesthesia), Clinical Officers (Anaesthesia) and Nursing Anaesthesia."
)
GOVERNANCE = "\n".join([
    "1 | Annual General Meeting (AGM) | Supreme decision-making body of the Association",
    "2 | President | Overall leadership • Official representation • Strategic oversight",
    "3 | Vice President | Supports the President and acts on delegated authority when required",
    "4 | General Secretary | Administration • Records • Meetings • Coordination",
    "4 | Treasurer | Financial management • Budget • Financial reporting",
    "4 | Publicity Secretary | Communication • Media • Public relations",
    "5 | Assistant General Secretary | Supports the General Secretary",
    "5 | Assistant Treasurer | Supports the Treasurer",
    "5 | Assistant Publicity Secretary | Supports the Publicity Secretary",
])


def fill(apps, schema_editor):
    SiteSettings = apps.get_model("core", "SiteSettings")
    s, _ = SiteSettings.objects.get_or_create(pk=1)
    if s.vision.strip() in ("", OLD_VISION):
        s.vision = VISION
    if s.mission.strip() in ("", OLD_MISSION):
        s.mission = MISSION
    for field, value in [
        ("about", ABOUT), ("objectives", COMMITMENTS), ("tagline", MOTTO), ("milestones", MILESTONES),
        ("founding_members", FOUNDERS), ("founding_note", FOUNDING_NOTE), ("governance", GOVERNANCE),
    ]:
        if not (getattr(s, field) or "").strip():
            setattr(s, field, value)
    if not s.founded_year:
        s.founded_year = 2018
    s.save()

    Event = apps.get_model("events", "Event")
    slug = "5th-international-anaesthesia-scientific-conference-agm"
    if not Event.objects.filter(slug=slug).exists():
        Event.objects.create(
            title="5th International Anaesthesia Scientific Conference & AGM",
            slug=slug,
            kind="conference",
            venue="Millennium Tower-1 (PSSF Conference Hall)",
            city="Dar es Salaam",
            start_date=date(2027, 5, 5),
            end_date=date(2027, 5, 7),
            registration_open=False,
            is_published=True,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0005_alter_sitesettings_objectives"),
        ("events", "0001_initial"),
    ]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
