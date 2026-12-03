from django import template

from dashboard.views import awaiting_badge

register = template.Library()


@register.simple_tag(takes_context=True)
def tp_awaiting(context):
    """Payments waiting for confirmation (shown on the phone dock)."""
    request = context.get("request")
    return awaiting_badge(request) if request else ""
