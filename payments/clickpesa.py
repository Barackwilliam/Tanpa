"""ClickPesa collections: USSD push to the payer's phone, and a hosted checkout page.

API: https://docs.clickpesa.com (base /third-parties). Flow:
1. POST /third-parties/generate-token with headers client-id + api-key -> {"token": "Bearer ..."} (1 hour).
2. POST /third-parties/payments/initiate-ussd-push-request {amount, currency, orderReference, phoneNumber}.
   ClickPesa works out the network from the phone number.
3. We never trust a webhook alone: every webhook, and the waiting page, ask
   GET /third-parties/payments/{orderReference} and only a SUCCESS/SETTLED answer for the
   exact amount marks the payment paid. So a lost webhook only delays the update.

Each attempt gets its own orderReference ("<payment reference>X<n>") because ClickPesa
rejects a reused one; all attempts are remembered in payment.gateway_response["clickpesa"].

Settings come from environment variables (settings.CLICKPESA). Start with the sandbox
(CLICKPESA_LIVE=false) and switch to live once ClickPesa approves the account.
"""

import hashlib
import hmac
import json
import logging
import re

import requests
from django.conf import settings
from django.core.cache import cache
from django.db import transaction

logger = logging.getLogger(__name__)

SANDBOX_URL = "https://api-sandbox.clickpesa.com"
LIVE_URL = "https://api.clickpesa.com"
PAID_STATES = {"SUCCESS", "SETTLED"}
FAILED_STATES = {"FAILED", "REJECTED", "CANCELLED", "EXPIRED", "REVERSED", "REFUNDED"}


class ClickPesaError(Exception):
    pass


def config():
    return settings.CLICKPESA


def is_enabled():
    c = config()
    return bool(c["ENABLED"] and c["CLIENT_ID"] and c["API_KEY"])


def is_live():
    return bool(config()["LIVE"])


def base_url():
    return (config().get("BASE_URL") or (LIVE_URL if is_live() else SANDBOX_URL)).rstrip("/")


def normalize_msisdn(phone):
    """0758 420 006 / +255758420006 / 758420006 -> 255758420006."""
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("0") and len(digits) == 10:
        digits = "255" + digits[1:]
    elif len(digits) == 9:
        digits = "255" + digits
    if not re.fullmatch(r"255[67]\d{8}", digits):
        raise ClickPesaError("Enter a valid Tanzanian mobile number, e.g. 0758 420 006.")
    return digits


# --- HTTP ------------------------------------------------------------------

def _token(refresh=False):
    key = f"clickpesa_token:{base_url()}"
    token = None if refresh else cache.get(key)
    if token:
        return token
    c = config()
    try:
        resp = requests.post(f"{base_url()}/third-parties/generate-token",
                             headers={"client-id": c["CLIENT_ID"], "api-key": c["API_KEY"]}, timeout=15)
        data = resp.json() if resp.content else {}
    except (requests.RequestException, ValueError) as exc:
        logger.exception("ClickPesa token request failed")
        raise ClickPesaError("The payment service is unavailable right now. Please try again shortly.") from exc
    token = data.get("token")
    if resp.status_code != 200 or not token:
        logger.error("ClickPesa token error %s: %s", resp.status_code, data)
        raise ClickPesaError("The payment service is unavailable right now. Please try again shortly.")
    if not token.lower().startswith("bearer "):
        token = f"Bearer {token}"
    cache.set(key, token, 55 * 60)
    return token


def _call(method, path, body=None, timeout=25):
    """Authenticated request; retries once with a fresh token on 401."""
    for attempt in (1, 2):
        headers = {"Authorization": _token(refresh=attempt == 2), "Content-Type": "application/json"}
        if body is not None and config()["CHECKSUM_KEY"]:
            body = {k: v for k, v in body.items() if k not in ("checksum", "checksumMethod")}
            body["checksum"] = checksum(body)
        try:
            resp = requests.request(method, f"{base_url()}{path}", json=body, headers=headers, timeout=timeout)
            data = resp.json() if resp.content else {}
        except (requests.RequestException, ValueError) as exc:
            logger.exception("ClickPesa %s %s failed", method, path)
            raise ClickPesaError("Could not reach the payment service. Please try again.") from exc
        if resp.status_code == 401 and attempt == 1:
            continue
        if resp.status_code >= 400:
            logger.error("ClickPesa %s %s -> %s: %s", method, path, resp.status_code, data)
            msg = data.get("message") if isinstance(data, dict) else ""
            raise ClickPesaError(_friendly(msg, resp.status_code))
        return data
    raise ClickPesaError("The payment service is unavailable right now. Please try again shortly.")


def _friendly(msg, status):
    msg = (msg or "").strip()
    if status == 409:
        return "This payment request was already sent. Please check your phone or try again."
    if msg and len(msg) < 140:
        return msg
    return "The payment request was rejected. Please check the number and try again."


# --- Checksums (HMAC-SHA256 over key-sorted compact JSON) --------------------

def _canonical(obj):
    if isinstance(obj, dict):
        return {k: _canonical(obj[k]) for k in sorted(obj)}
    if isinstance(obj, list):
        return [_canonical(i) for i in obj]
    return obj


def checksum(payload, key=None):
    key = key if key is not None else config()["CHECKSUM_KEY"]
    raw = json.dumps(_canonical(payload), separators=(",", ":"), ensure_ascii=False)
    return hmac.new(key.encode(), raw.encode(), hashlib.sha256).hexdigest()


def webhook_is_signed_ok(payload):
    """True/False when we have a checksum key; None when we can't check (no key)."""
    key = config()["CHECKSUM_KEY"]
    if not key:
        return None
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or not isinstance(data.get("checksum"), str):
        return False
    signed = {k: v for k, v in data.items() if k not in ("checksum", "checksumMethod")}
    return hmac.compare_digest(checksum(signed, key), data["checksum"])


def webhook_order_reference(payload):
    data = payload.get("data") if isinstance(payload, dict) else None
    data = data if isinstance(data, dict) else (payload if isinstance(payload, dict) else {})
    return str(data.get("orderReference") or data.get("order_reference") or "")


# --- Payments ----------------------------------------------------------------

def _new_order_reference(payment):
    """Remember a fresh orderReference for this attempt (row-locked, no lost updates)."""
    from .models import Payment

    with transaction.atomic():
        p = Payment.objects.select_for_update().get(pk=payment.pk)
        gr = dict(p.gateway_response or {})
        orders = list(gr.get("clickpesa") or [])
        ref = f"{p.reference}X{len(orders) + 1}"
        orders.append(ref)
        gr["clickpesa"] = orders
        Payment.objects.filter(pk=p.pk).update(gateway_response=gr)
    payment.gateway_response = gr
    return ref


def payment_for_order(order_reference):
    from .models import Payment

    base = order_reference.rsplit("X", 1)[0] if "X" in order_reference else order_reference
    p = Payment.objects.filter(reference=base).first()
    if p and order_reference in ((p.gateway_response or {}).get("clickpesa") or [order_reference]):
        return p
    return None


def ussd_push(payment, phone):
    msisdn = normalize_msisdn(phone)
    order = _new_order_reference(payment)
    data = _call("POST", "/third-parties/payments/initiate-ussd-push-request", {
        "amount": str(payment.amount), "currency": "TZS", "orderReference": order, "phoneNumber": msisdn,
    })
    return msisdn, order, data


def hosted_checkout(payment, name="", email="", phone=""):
    order = _new_order_reference(payment)
    body = {"orderReference": order, "orderCurrency": "TZS", "totalPrice": str(payment.amount),
            "description": payment.description[:120]}
    if name:
        body["customerName"] = name[:80]
    if email:
        body["customerEmail"] = email
    if phone:
        try:
            body["customerPhone"] = normalize_msisdn(phone)
        except ClickPesaError:
            pass
    data = _call("POST", "/third-parties/checkout-link/generate-checkout-url", body)
    link = data.get("checkoutLink") if isinstance(data, dict) else None
    if not link:
        raise ClickPesaError("Could not open the payment page. Please try again.")
    return order, link


def query(order_reference):
    data = _call("GET", f"/third-parties/payments/{order_reference}", timeout=15)
    return data if isinstance(data, list) else ([data] if isinstance(data, dict) and data else [])


def sync(payment, throttle=0):
    """Ask ClickPesa about every attempt of this payment and update it.

    Returns the state of the latest attempt: "paid", "failed" (declined / timed out, the member
    can simply try again) or "pending". A declined prompt never closes the payment itself.
    throttle: seconds between checks of the same payment (the waiting page polls).
    """
    orders = (payment.gateway_response or {}).get("clickpesa") or []
    if payment.status == payment.Status.PAID:
        return "paid"
    if not orders or not payment.is_open or not is_enabled():
        return "pending"
    if throttle and not cache.add(f"clickpesa_sync:{payment.pk}", 1, throttle):
        return cache.get(f"clickpesa_last:{payment.pk}", "pending")
    latest = "pending"
    for order in reversed(orders):
        try:
            rows = query(order)
        except ClickPesaError:
            continue
        for row in rows:
            state = str(row.get("status") or "").upper()
            if state in PAID_STATES:
                try:
                    amount_ok = int(float(row.get("collectedAmount") or row.get("amount") or 0)) == payment.amount
                except (TypeError, ValueError):
                    amount_ok = False
                if amount_ok:
                    payment.mark_paid(external_reference=str(row.get("paymentReference") or row.get("id") or order))
                else:
                    _flag_for_treasurer(payment, f"ClickPesa {order}: amount {row.get('collectedAmount')} "
                                                 f"does not match TZS {payment.amount}.")
                return "paid" if payment.status == payment.Status.PAID else "pending"
            if order == orders[-1] and state in FAILED_STATES:
                latest = "failed"
    cache.set(f"clickpesa_last:{payment.pk}", latest, 60)
    return latest


def _flag_for_treasurer(payment, note):
    from .models import Payment

    Payment.objects.filter(pk=payment.pk, status__in=Payment.OPEN_STATUSES).update(
        status=Payment.Status.AWAITING_CONFIRMATION)
    payment.refresh_from_db()
    payment.notes = (payment.notes + "\n" + note).strip()
    payment.save(update_fields=["notes"])
