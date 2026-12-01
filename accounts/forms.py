from django import forms
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.utils.translation import gettext_lazy as _


PASSWORD_HELP_TEXT = _(
    "8–15 characters; include uppercase and lowercase letters, "
    "a number, and a special character."
)


class PasswordPolicyFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["new_password1"]
        field.max_length = 15
        field.help_text = PASSWORD_HELP_TEXT
        field.widget.attrs.update({
            "maxlength": "15",
            "autocomplete": "new-password",
        })


class HostelMatePasswordChangeForm(PasswordPolicyFormMixin, PasswordChangeForm):
    pass


class HostelMateSetPasswordForm(PasswordPolicyFormMixin, SetPasswordForm):
    pass
