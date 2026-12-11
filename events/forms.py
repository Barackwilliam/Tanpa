from django import forms
from django.contrib.humanize.templatetags.humanize import intcomma

from .models import EventRegistration


class EventRegistrationForm(forms.ModelForm):
    class Meta:
        model = EventRegistration
        fields = ["full_name", "phone", "institution"]
        labels = {"full_name": "Name as it should appear on your badge", "institution": "Institution / hospital"}

    def __init__(self, *args, fee_options=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fee_options = {str(f.pk): f for f in (fee_options or [])}
        if self.fee_options:
            choices = [(k, f"{f.category} · TZS {intcomma(f.current_amount)}") for k, f in self.fee_options.items()]
            self.fields["fee_choice"] = forms.ChoiceField(
                label="Registration category", choices=choices, widget=forms.RadioSelect,
                initial=choices[0][0] if len(choices) == 1 else None,
            )
            self.order_fields(["fee_choice", "full_name", "phone", "institution"])

    @property
    def chosen_fee(self):
        return self.fee_options.get(self.cleaned_data.get("fee_choice")) if self.fee_options else None
