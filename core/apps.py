from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        from . import context_processors, images

        context_processors.connect_signals()
        images.connect_signals()
        _no_autofocus()


def _no_autofocus():
    """Django's auth forms autofocus a field, which pops the phone keyboard over the page."""
    from django.contrib.auth import forms as auth_forms

    for form in (auth_forms.PasswordResetForm, auth_forms.SetPasswordForm,
                 auth_forms.PasswordChangeForm, auth_forms.AuthenticationForm):
        for field in form.base_fields.values():
            field.widget.attrs.pop("autofocus", None)
