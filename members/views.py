from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from events.models import EventRegistration
from payments.models import FeeSchedule, Payment

from .forms import ProfileForm, RegistrationForm, VerifyLookupForm
from .idcard import render_id_card
from .models import Member


def member_required(view):
    """Logged in AND has a member profile (staff-only accounts are sent to the staff area)."""

    @login_required
    def wrapper(request, *args, **kwargs):
        if not hasattr(request.user, "member"):
            if request.user.is_staff:
                return redirect("dashboard:home")
            messages.info(request, "Please complete your membership details first.")
            return redirect("members:register")
        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    wrapper.__doc__ = view.__doc__
    return wrapper


def register(request):
    if request.user.is_authenticated and hasattr(request.user, "member"):
        return redirect("members:dashboard")
    if request.user.is_authenticated:
        messages.info(request, "You are signed in as staff. Sign out to register a member account.")
        return redirect("dashboard:home")
    form = RegistrationForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        member = form.save()
        login(request, member.user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            request,
            f"Welcome, {member.first_name}! Your account is ready. Pay the entry fee and annual "
            "subscription to receive your membership number and ID card.",
        )
        return redirect("members:dashboard")
    fees = FeeSchedule.for_year()
    return render(request, "members/register.html", {"form": form, "fees": fees})


@member_required
def dashboard(request):
    member = request.user.member
    year = timezone.localdate().year
    fees = FeeSchedule.for_year(year)
    payments = request.user.payments.select_related("event_registration__event")[:10]
    open_payments = [p for p in payments if p.is_open]
    registrations = (
        EventRegistration.objects.filter(user=request.user).select_related("event").order_by("-event__start_date")
    )
    from events.models import Event

    upcoming = Event.objects.filter(is_published=True, end_date__gte=timezone.localdate()).order_by("start_date")[:3]
    from django.conf import settings as dj_settings

    from .idcard import guilloche_svg

    return render(request, "members/dashboard.html", {
        "guilloche": guilloche_svg(),
        "annual_due": member.annual_due(year),
        "card_unlocked": member.has_card_access,
        "qr": _qr_data_uri(f"{dj_settings.SITE_URL}{member.get_verify_url()}") if member.membership_number else "",
        "photo_url": member.photo.url if member.photo else "",
        "initials": (member.first_name[:1] + member.last_name[:1]).upper(),
        "member": member,
        "year": year,
        "fees": fees,
        "payments": payments,
        "open_payments": open_payments,
        "registrations": registrations,
        "upcoming": upcoming,
        "paid_years": member.paid_years(),
    })


@member_required
def profile(request):
    member = request.user.member
    form = ProfileForm(request.POST or None, request.FILES or None, instance=member)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("members:dashboard")
    return render(request, "members/profile.html", {"form": form, "member": member})


@member_required
def security(request):
    """Login & security: sign-in details and password change (passwords are hashed, never shown)."""
    form = PasswordChangeForm(request.user, request.POST or None)
    for name, ac in (("old_password", "current-password"), ("new_password1", "new-password"), ("new_password2", "new-password")):
        form.fields[name].widget.attrs["autocomplete"] = ac
    if request.method == "POST" and form.is_valid():
        update_session_auth_hash(request, form.save())
        messages.success(request, "Your password has been changed.")
        return redirect("members:security")
    return render(request, "members/security.html", {"form": form, "member": request.user.member})


@member_required
def payments(request):
    from django.db.models import Count, Sum

    qs = request.user.payments.select_related("event_registration__event")
    paid = request.user.payments.filter(status="paid").aggregate(total=Sum("amount"), n=Count("id"))
    return render(request, "members/payments.html", {
        "payments": qs,
        "member": request.user.member,
        "total_paid": paid["total"] or 0,
        "paid_count": paid["n"],
    })


@member_required
@require_POST
def start_payment(request, purpose):
    member = request.user.member
    year = timezone.localdate().year
    fees = FeeSchedule.for_year(year)
    if fees is None:
        messages.info(request, "Membership fees have not been published yet. Please check back soon.")
        return redirect("members:dashboard")

    if purpose in ("joining", "entry"):
        # Step 1: entry fee only. It makes the member active and issues the number.
        if member.entry_fee_paid:
            return redirect("members:dashboard")
        purpose, amount = Payment.Purpose.ENTRY, fees.entry_fee
    elif purpose == "card":
        # ID card fee (one-time), available once the member is active.
        if not member.entry_fee_paid:
            messages.info(request, "Pay the entry fee first to become a member.")
            return redirect("members:dashboard")
        if member.has_card_access:
            return redirect("members:card")
        purpose, amount = Payment.Purpose.CARD, fees.card_fee
    elif purpose == "annual":
        try:
            year = int(request.POST.get("year") or year)
        except ValueError:
            year = timezone.localdate().year
        if year < 2000 or year > timezone.localdate().year + 1:
            messages.error(request, "That subscription year is not available.")
            return redirect("members:dashboard")
        if not member.entry_fee_paid:
            messages.info(request, "Pay the entry fee first to become a member.")
            return redirect("members:dashboard")
        if member.has_paid_year(year):
            messages.info(request, f"Your {year} subscription is already paid.")
            return redirect("members:dashboard")
        amount = (FeeSchedule.for_year(year) or fees).annual_fee
    else:
        return redirect("members:dashboard")

    existing = Payment.objects.filter(
        user=request.user, purpose=purpose, year=year, status__in=Payment.OPEN_STATUSES
    ).first()
    if existing:
        if existing.status == Payment.Status.PENDING and existing.amount != amount:
            existing.amount = amount
            existing.save(update_fields=["amount"])
        return redirect("payments:checkout", reference=existing.reference)
    payment = Payment.objects.create(user=request.user, purpose=purpose, year=year, amount=amount, phone=member.phone)
    return redirect("payments:checkout", reference=payment.reference)


def _qr_data_uri(url):
    import base64
    import io

    import qrcode

    q = qrcode.QRCode(box_size=10, border=1)
    q.add_data(url)
    q.make(fit=True)
    buf = io.BytesIO()
    q.make_image(fill_color="#04361a", back_color="white").save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@member_required
def card(request):
    """The member's ID card shown on screen (front and back), with the PDF download."""
    from django.conf import settings

    from .idcard import guilloche_svg

    member = request.user.member
    year = timezone.localdate().year
    verify_url = f"{settings.SITE_URL}{member.get_verify_url()}"
    return render(request, "members/card.html", {
        "member": member,
        "year": year,
        "fees": FeeSchedule.for_year(year),
        "qr": _qr_data_uri(verify_url) if member.membership_number else "",
        "verify_url": verify_url,
        "guilloche": guilloche_svg(),
        "photo_url": member.photo.url if member.photo else "",
        "initials": (member.first_name[:1] + member.last_name[:1]).upper(),
        "is_active": member.is_active_member,
        "card_unlocked": member.has_card_access,
    })


def sample_card_context():
    """Context for the example card on public pages: real QR pointing at the verify page."""
    from django.conf import settings
    from django.urls import reverse

    from .idcard import guilloche_svg

    from django.templatetags.static import static

    year = timezone.localdate().year
    return {
        "guilloche": guilloche_svg(),
        "qr": _qr_data_uri(f"{settings.SITE_URL}{reverse('members:verify_lookup')}"),
        "year": year,
        "sample_number": f"TANPA/{year}/0001",
        "sample_photo": static("img/sample-avatar.svg"),
    }


@member_required
def id_card(request):
    member = request.user.member
    if not member.is_active_member:
        messages.error(request, "The ID card is available to active members only. Please pay the entry fee first.")
        return redirect("members:dashboard")
    if not member.has_card_access:
        messages.info(request, "Pay the ID card fee to unlock your membership card.")
        return redirect("members:card")
    if not member.photo:
        messages.warning(request, "Please upload a passport photo before downloading your ID card.")
        return redirect("members:profile")
    pdf = render_id_card(member, timezone.localdate().year)
    resp = HttpResponse(pdf, content_type="application/pdf")
    fname = (member.membership_number or "card").replace("/", "-")
    resp["Content-Disposition"] = f'attachment; filename="TANPA-ID-{fname}.pdf"'
    return resp


def verify(request, token):
    member = get_object_or_404(Member.objects.select_related("user"), verification_token=token)
    year = timezone.localdate().year
    return render(request, "members/verify.html", {"m": member, "year": year, "status": member.status_for(year)})


def _lookup_loose(text):
    """Accept the number typed loosely: 'tanpa 2026 1', '2026/0001', 'TANPA-2026-0001'."""
    import re

    m = re.search(r"(\d{4})\D+(\d{1,5})\s*$", text)
    if not m:
        return None
    year, seq = m.group(1), int(m.group(2))
    candidates = {f"TANPA/{year}/{seq:04d}", f"TANPA/{year}/{seq:03d}", f"TANPA/{year}/{seq}"}
    return Member.objects.filter(membership_number__in=candidates).first()


def verify_lookup(request):
    form = VerifyLookupForm(request.GET or None)
    not_found = False
    searched = ""
    if request.GET and form.is_valid():
        number = " ".join(form.cleaned_data["number"].split()).upper()
        searched = number
        m = Member.objects.filter(membership_number__iexact=number).first() or _lookup_loose(number)
        if m:
            return redirect("members:verify", token=m.verification_token)
        not_found = True
    import re

    return render(request, "members/verify_lookup.html", {
        "form": form,
        "not_found": not_found,
        "searched": searched,
        "bad_format": bool(searched) and not re.fullmatch(r"TANPA/\d{4}/\d{3,5}", searched),
        "example": f"TANPA/{timezone.localdate().year}/0001",
    })
