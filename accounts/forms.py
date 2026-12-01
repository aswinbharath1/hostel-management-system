from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.utils.translation import gettext_lazy as _


PASSWORD_HELP_TEXT = _(
    "8–15 characters; include uppercase and lowercase letters, "
    "a number, and a special character."
)


class HostelMatePasswordChangeForm(PasswordChangeForm):
    new_password1 = PasswordChangeForm.base_fields["new_password1"].__class__(
        label=_("New password"),
        help_text=PASSWORD_HELP_TEXT,
        strip=False,
        max_length=15,
        widget=PasswordChangeForm.base_fields["new_password1"].widget.__class__(
            attrs={"autocomplete": "new-password", "maxlength": "15"}
        ),
    )


class HostelMateSetPasswordForm(SetPasswordForm):
    new_password1 = SetPasswordForm.base_fields["new_password1"].__class__(
        label=_("New password"),
        help_text=PASSWORD_HELP_TEXT,
        strip=False,
        max_length=15,
        widget=SetPasswordForm.base_fields["new_password1"].widget.__class__(
            attrs={"autocomplete": "new-password", "maxlength": "15"}
        ),
    )
