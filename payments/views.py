import json
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from core.models import SiteSettings

from . import azampay, clickpesa
from .forms import ManualPaymentForm, MobilePaymentForm
from .models import Payment

logger = logging.getLogger(__name__)


def _own_payment(request, reference):
    payment = get_object_or_404(Payment.objects.select_related("event_registration__event"), reference=reference)
    if payment.user_id != request.user.id and not request.user.is_staff:
        raise Http404
    return payment


def _after_payment_url(payment):
    if payment.purpose == Payment.Purpose.EVENT and payment.event_registration_id:
        return payment.event_registration.event.get_absolute_url()
    return "members:dashboard"


@login_required
def checkout(request, reference):
    payment = _own_payment(request, reference)
    if payment.is_open and _gateway() == "clickpesa" and (payment.gateway_response or {}).get("clickpesa"):
        clickpesa.sync(payment, throttle=4)  # e.g. back from the ClickPesa page
        payment.refresh_from_db()
    if payment.status == Payment.Status.PAID:
        return redirect("payments:receipt", reference=reference)
    return render(request, "payments/checkout.html", _checkout_ctx(request, payment))


def _gateway():
    """'clickpesa' (preferred), 'azampay' or None."""
    if clickpesa.is_enabled():
        return "clickpesa"
    if azampay.is_enabled():
        return "azampay"
    return None


def _local_phone(phone):
    """255758420006 -> 0758 420 006 (what people type and read)."""
    d = "".join(c for c in (phone or "") if c.isdigit())
    if d.startswith("255") and len(d) == 12:
        d = "0" + d[3:]
    return f"{d[:4]} {d[4:7]} {d[7:]}" if len(d) == 10 else (phone or "")


def _checkout_ctx(request, payment, **extra):
    site = SiteSettings.load()
    phone = payment.phone or getattr(getattr(request.user, "member", None), "phone", "")
    return {
        "payment": payment,
        "mobile_form": MobilePaymentForm(initial={"phone": _local_phone(phone)}),
        "manual_form": ManualPaymentForm(),
        "gateway": _gateway(),
        "gateway_sandbox": _gateway() == "clickpesa" and not clickpesa.is_live(),
        "mobile_enabled": _gateway() is not None,
        "manual_enabled": site.has_manual_payment_details,
        **extra,
    }


@login_required
@require_POST
def pay_mobile(request, reference):
    payment = _own_payment(request, reference)
    gateway = _gateway()
    if not payment.is_open or gateway is None:
        return redirect("payments:checkout", reference=reference)
    form = MobilePaymentForm(request.POST)
    if not form.is_valid() or (gateway == "azampay" and not form.cleaned_data.get("provider")):
        messages.error(request, "Please enter the phone number you will pay from.")
        return redirect("payments:checkout", reference=reference)
    phone = form.cleaned_data["phone"]
    # Save our side BEFORE asking the gateway: its callback can arrive before this request ends,
    # and must never be overwritten by a later save (that used to undo a PAID status).
    Payment.objects.filter(pk=payment.pk, status__in=Payment.OPEN_STATUSES).update(
        method=Payment.Method.MOBILE, status=Payment.Status.PENDING)
    try:
        if gateway == "clickpesa":
            msisdn, order, _ = clickpesa.ussd_push(payment, phone)
            provider = "ClickPesa"
        else:
            msisdn, data = azampay.mno_checkout(payment, phone, form.cleaned_data["provider"])
            provider = form.cleaned_data["provider"]
            Payment.objects.filter(pk=payment.pk).update(
                gateway_response={**(payment.gateway_response or {}), "checkout": data})
    except (clickpesa.ClickPesaError, azampay.AzamPayError) as exc:
        messages.error(request, str(exc))
        return redirect("payments:checkout", reference=reference)
    Payment.objects.filter(pk=payment.pk).update(phone=msisdn, provider=provider)
    return redirect("payments:waiting", reference=reference)


@login_required
@require_POST
def pay_hosted(request, reference):
    """ClickPesa hosted page: cards and every other method ClickPesa offers."""
    payment = _own_payment(request, reference)
    if not payment.is_open or _gateway() != "clickpesa":
        return redirect("payments:checkout", reference=reference)
    member = getattr(request.user, "member", None)
    Payment.objects.filter(pk=payment.pk, status__in=Payment.OPEN_STATUSES).update(
        method=Payment.Method.MOBILE, status=Payment.Status.PENDING, provider="ClickPesa")
    try:
        _, link = clickpesa.hosted_checkout(
            payment, name=getattr(member, "full_name", "") or request.user.get_full_name(),
            email=request.user.email, phone=getattr(member, "phone", ""))
    except clickpesa.ClickPesaError as exc:
        messages.error(request, str(exc))
        return redirect("payments:checkout", reference=reference)
    return redirect(link)


@login_required
def waiting(request, reference):
    payment = _own_payment(request, reference)
    if payment.status == Payment.Status.PAID:
        return redirect("payments:receipt", reference=reference)
    if not payment.is_open:
        return redirect("payments:checkout", reference=reference)
    return render(request, "payments/waiting.html", {
        "payment": payment, "hosted": request.GET.get("from") == "page", "phone": _local_phone(payment.phone),
        "gateway_sandbox": _gateway() == "clickpesa" and not clickpesa.is_live(),
    })


@login_required
def status_json(request, reference):
    payment = _own_payment(request, reference)
    attempt = "pending"
    if payment.is_open and _gateway() == "clickpesa":
        attempt = clickpesa.sync(payment, throttle=4)
        payment.refresh_from_db()
    return JsonResponse({"status": payment.status, "label": payment.get_status_display(), "attempt": attempt})


@login_required
@require_POST
def pay_manual(request, reference):
    payment = _own_payment(request, reference)
    if not payment.is_open:
        return redirect("payments:checkout", reference=reference)
    form = ManualPaymentForm(request.POST, request.FILES, instance=payment)
    if not form.is_valid():
        ctx = _checkout_ctx(request, payment, open_manual=True)
        ctx["manual_form"] = form
        return render(request, "payments/checkout.html", ctx)
    p = form.save(commit=False)
    p.method = Payment.Method.MANUAL
    p.status = Payment.Status.AWAITING_CONFIRMATION
    p.save()
    messages.success(
        request,
        "Thank you! Your payment details were submitted. You will be notified once the treasurer confirms it.",
    )
    return redirect(_after_payment_url(p))


@login_required
@require_POST
def pay_sandbox(request, reference):
    if not settings.PAYMENT_SANDBOX:
        raise Http404
    payment = _own_payment(request, reference)
    if payment.is_open:
        payment.method = Payment.Method.SANDBOX
        payment.save(update_fields=["method"])
        payment.mark_paid(external_reference="SANDBOX")
        messages.success(request, "Test payment completed.")
    return redirect("payments:receipt", reference=reference)


@login_required
@require_POST
def cancel(request, reference):
    payment = _own_payment(request, reference)
    if payment.status == Payment.Status.PENDING:
        payment.status = Payment.Status.CANCELLED
        payment.save(update_fields=["status"])
        messages.info(request, "Payment cancelled.")
    return redirect(_after_payment_url(payment))


@login_required
def receipt(request, reference):
    payment = _own_payment(request, reference)
    if payment.status != Payment.Status.PAID:
        return redirect("payments:checkout", reference=reference)
    return render(request, "payments/receipt.html", {"payment": payment})


@csrf_exempt
@require_POST
def azampay_callback(request, token):
    expected = settings.AZAMPAY.get("CALLBACK_TOKEN") or ""
    if not expected or not constant_time_compare(token, expected):
        return HttpResponseForbidden("bad token")
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        data = request.POST.dict()
    reference, ok, txn = azampay.parse_callback(data)
    logger.info("AzamPay callback for %s ok=%s", reference, ok)
    payment = Payment.objects.filter(reference=reference).first()
    if payment is None:
        return JsonResponse({"success": False, "message": "unknown reference"}, status=404)
    payment.gateway_response = {**(payment.gateway_response or {}), "callback": data}
    payment.save(update_fields=["gateway_response"])
    if ok:
        try:
            amount_ok = int(float(data.get("amount", payment.amount))) == payment.amount
        except (TypeError, ValueError):
            amount_ok = False
        if amount_ok:
            payment.mark_paid(external_reference=txn)
        else:
            payment.status = Payment.Status.AWAITING_CONFIRMATION
            payment.notes = (payment.notes + "\nAmount mismatch in gateway callback; check manually.").strip()
            payment.save(update_fields=["status", "notes"])
    else:
        payment.mark_failed(str(data.get("message", "")))
    return JsonResponse({"success": True})


@csrf_exempt
@require_POST
def clickpesa_webhook(request):
    """ClickPesa says something happened; we confirm it with ClickPesa's API before acting."""
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"ok": False}, status=400)
    signed = clickpesa.webhook_is_signed_ok(data)
    order = clickpesa.webhook_order_reference(data)
    logger.info("ClickPesa webhook %s order=%s checksum=%s", data.get("event"), order, signed)
    if signed is False:
        return JsonResponse({"ok": False, "message": "bad checksum"}, status=401)
    payment = clickpesa.payment_for_order(order) if order else None
    if payment is None:
        return JsonResponse({"ok": True, "message": "unknown order"})
    clickpesa.sync(payment)
    return JsonResponse({"ok": True})


def healthz(request):
    return HttpResponse("ok")
