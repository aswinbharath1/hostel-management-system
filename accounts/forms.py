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


class ResidentProfileImageForm(forms.Form):
    MAX_IMAGE_SIZE = 5 * 1024 * 1024
    profile_image = forms.ImageField(required=False)

    def clean_profile_image(self):
        image = self.cleaned_data.get("profile_image")
        if not image:
            return image
        if image.size > self.MAX_IMAGE_SIZE:
            raise forms.ValidationError("Profile image must be 5 MB or smaller.")
        image_format = getattr(getattr(image, "image", None), "format", None)
        extensions = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
        if image_format not in extensions:
            raise forms.ValidationError("Please upload a JPG, PNG, or WebP image.")

        # Ensure the stored filename extension matches the verified image bytes.
        image.name = f"profile-image.{extensions[image_format]}"
        return image
