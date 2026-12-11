import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


class Event(models.Model):
    class Kind(models.TextChoices):
        CONFERENCE = "conference", "Scientific conference & AGM"
        AGM = "agm", "Annual General Meeting"
        TRAINING = "training", "Training / workshop"
        MEETING = "meeting", "Meeting"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.CONFERENCE)
    theme = models.CharField(max_length=255, blank=True)
    summary = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    venue = models.CharField(max_length=200)
    city = models.CharField(max_length=80)
    start_date = models.DateField()
    end_date = models.DateField()
    banner = models.ImageField(upload_to="events/", blank=True)
    poster = models.ImageField(upload_to="events/posters/", blank=True, help_text="Official poster / flyer (shown on the event page, downloadable)")
    promo_video = models.FileField(
        "Promo video", upload_to="events/video/", blank=True,
        help_text="Short MP4 invitation video (keep it under ~10 MB so it loads fast on phones)",
    )
    early_until = models.DateField(
        "Early registration until", null=True, blank=True,
        help_text="Last day of early fees. From the next day the late fees in the fee table apply.",
    )

    member_fee = models.PositiveIntegerField(
        "Fee for active members (TZS)", null=True, blank=True, help_text="Leave empty until the fee is decided. 0 = free."
    )
    non_member_fee = models.PositiveIntegerField("Fee for non-members (TZS)", null=True, blank=True)
    programme = models.TextField(blank=True, help_text="One item per line, e.g. '08:00 – Registration'")
    members_only = models.BooleanField(default=False, help_text="Only active members may register")
    registration_open = models.BooleanField(default=False)
    registration_deadline = models.DateField(null=True, blank=True)
    capacity = models.PositiveIntegerField(null=True, blank=True, help_text="Leave empty for unlimited")
    cpd_points = models.PositiveIntegerField("CPD points", null=True, blank=True)
    is_published = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:200] or "event"
            slug, n = base, 2
            while Event.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("events:detail", args=[self.slug])

    @property
    def is_upcoming(self):
        return self.end_date >= timezone.localdate()

    @property
    def confirmed_count(self):
        return self.registrations.filter(status=EventRegistration.Status.CONFIRMED).count()

    @property
    def is_full(self):
        return self.capacity is not None and self.confirmed_count >= self.capacity

    @property
    def can_register(self):
        today = timezone.localdate()
        if not (self.is_published and self.registration_open) or self.end_date < today:
            return False
        if self.registration_deadline and today > self.registration_deadline:
            return False
        if self.has_fee_table:
            return not self.is_full
        if self.member_fee is None or (not self.members_only and self.non_member_fee is None):
            return False
        return not self.is_full

    @property
    def calendar_url(self):
        """Google Calendar 'add event' link (all-day, end date exclusive)."""
        from datetime import timedelta
        from urllib.parse import urlencode

        dates = f"{self.start_date:%Y%m%d}/{self.end_date + timedelta(days=1):%Y%m%d}"
        return "https://calendar.google.com/calendar/render?" + urlencode({
            "action": "TEMPLATE", "text": self.title, "dates": dates,
            "location": f"{self.venue}, {self.city}", "details": self.summary or self.theme,
        })

    @property
    def fees_announced(self):
        return self.member_fee is not None or self.has_fee_table

    @property
    def has_fee_table(self):
        return self.fees.exists()

    @property
    def is_early(self):
        return self.early_until is None or timezone.localdate() <= self.early_until

    def fee_options(self, user):
        """Fee rows this user may register under online (TZS only; member rows need active membership)."""
        member = getattr(user, "member", None)
        active = member is not None and member.is_active_member
        return [f for f in self.fees.all() if f.currency == EventFee.Currency.TZS
                and (active or not f.members_only) and f.current_amount is not None]

    @property
    def programme_list(self):
        return [line.strip() for line in self.programme.splitlines() if line.strip()]

    def fee_for(self, user):
        member = getattr(user, "member", None)
        if member is not None and member.is_active_member:
            return self.member_fee or 0
        return self.non_member_fee or 0


class EventFee(models.Model):
    class Currency(models.TextChoices):
        TZS = "TZS", "TZS"
        USD = "USD", "USD"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="fees")
    category = models.CharField(max_length=80, help_text="e.g. TANPA Members, Anaesthesia Students")
    early_fee = models.PositiveIntegerField()
    late_fee = models.PositiveIntegerField(null=True, blank=True, help_text="Empty = no late rate for this category")
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.TZS)
    members_only = models.BooleanField(default=False, help_text="Only active TANPA members can pick this rate")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = "registration fee"

    def __str__(self):
        return f"{self.category}: {self.currency} {self.early_fee}"

    @property
    def current_amount(self):
        if self.event.is_early:
            return self.early_fee
        return self.late_fee  # None: closed for late registration


class EventRegistration(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Awaiting payment"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    class Category(models.TextChoices):
        MEMBER = "member", "TANPA member"
        NON_MEMBER = "non_member", "Non-member"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="event_registrations")
    category = models.CharField(max_length=20, choices=Category.choices)
    fee_category = models.CharField("Fee category", max_length=80, blank=True)
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)
    institution = models.CharField(max_length=200, blank=True)
    amount = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    badge_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created"]
        constraints = [models.UniqueConstraint(fields=["event", "user"], name="one_registration_per_event")]

    def __str__(self):
        return f"{self.full_name} → {self.event}"

    @property
    def badge_number(self):
        return f"{self.event.start_date.year}-{self.pk:05d}"

    def confirm(self):
        if self.status != self.Status.CONFIRMED:
            self.status = self.Status.CONFIRMED
            self.confirmed_at = timezone.now()
            self.save(update_fields=["status", "confirmed_at"])

    def get_verify_url(self):
        return reverse("events:verify", args=[self.badge_token])
