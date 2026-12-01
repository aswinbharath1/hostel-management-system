from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.utils.translation import gettext_lazy as _


PASSWORD_HELP_TEXT = _(
    "8–15 characters; include uppercase and lowercase letters, "
    "a number, and a special character."
)


class PasswordPolicyFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ("new_password1", "new_password2"):
            field = self.fields[field_name]
            field.max_length = 15
            field.widget.attrs.update({
                "maxlength": "15",
                "autocomplete": "new-password",
            })
        self.fields["new_password1"].help_text = PASSWORD_HELP_TEXT


class HostelMatePasswordChangeForm(PasswordPolicyFormMixin, PasswordChangeForm):
    pass


class HostelMateSetPasswordForm(PasswordPolicyFormMixin, SetPasswordForm):
    pass
