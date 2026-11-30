import warnings

from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from PIL import Image

from accounts.models import UserProfile
from marketplace.models import ListingCategory, ListingDestination
from operators.models import OperatorOrganization


class DashboardUserCreateForm(forms.Form):
    email = forms.EmailField(max_length=254)
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    role = forms.ChoiceField(
        choices=[
            (UserProfile.Role.CUSTOMER, "Customer"),
            (UserProfile.Role.OPERATOR, "Operator applicant"),
            (UserProfile.Role.STAFF, "Staff"),
        ],
        widget=forms.Select(attrs={"data-user-role": "true"}),
    )
    reason = forms.CharField(min_length=10, max_length=500, widget=forms.Textarea(attrs={"rows": 3}))
    legal_name = forms.CharField(max_length=255, required=False)
    trading_name = forms.CharField(max_length=255, required=False)
    organization_email = forms.EmailField(max_length=254, required=False)
    phone = forms.CharField(max_length=30, required=False)
    region = forms.CharField(max_length=100, required=False)
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        if User.objects.filter(username__iexact=email).exists():
            raise ValidationError("This email is already used as another account's username.")
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("role") == UserProfile.Role.OPERATOR:
            required = ("legal_name", "trading_name", "organization_email", "phone", "region", "address")
            for field in required:
                if not cleaned.get(field):
                    self.add_error(field, "This field is required for an operator application.")
            legal_name = cleaned.get("legal_name", "").strip()
            organization_email = cleaned.get("organization_email", "").strip().lower()
            if legal_name and organization_email and OperatorOrganization.objects.filter(
                legal_name__iexact=legal_name, email__iexact=organization_email
            ).exists():
                self.add_error(
                    "legal_name",
                    "An organization with this legal name and email already exists.",
                )
        return cleaned


class DashboardUserEditForm(forms.Form):
    email = forms.EmailField(max_length=254)
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    reason = forms.CharField(min_length=10, max_length=500, widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise ValidationError("An account with this email already exists.")
        if User.objects.filter(username__iexact=email).exclude(pk=self.user.pk).exists():
            raise ValidationError("This email is already used as another account's username.")
        return email


class DashboardUserActionForm(forms.Form):
    reason = forms.CharField(min_length=10, max_length=500, widget=forms.Textarea(attrs={"rows": 3}))


class PermanentUserDeletionForm(forms.Form):
    reason = forms.CharField(
        min_length=10,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3, "autocomplete": "off", "class": "form-control"}),
    )
    confirmed = forms.BooleanField(
        required=True,
        label="I understand this permanently deletes the account and cannot be undone.",
    )


class DashboardUserFilterForm(forms.Form):
    q = forms.CharField(required=False, max_length=120, label="Search")
    role = forms.ChoiceField(
        required=False,
        choices=[("", "All roles"), *UserProfile.Role.choices],
    )
    status = forms.ChoiceField(
        required=False,
        choices=[("", "All statuses"), ("active", "Active"), ("inactive", "Inactive")],
    )


class SearchFilterForm(forms.Form):
    q = forms.CharField(required=False, max_length=120, label="Search")
    status = forms.CharField(required=False, max_length=30)


class DateRangeFilterForm(forms.Form):
    from_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    to_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("from_date")
        end = cleaned.get("to_date")
        if start and end and start > end:
            raise ValidationError("The start date must be on or before the end date.")
        return cleaned


class OperatorApplicationDecisionForm(forms.Form):
    decision = forms.ChoiceField(choices=[("approved", "Approve"), ("rejected", "Reject")])
    reason = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={"rows": 3}))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("decision") == "rejected" and not cleaned.get("reason", "").strip():
            self.add_error("reason", "A reason is required when rejecting an application.")
        return cleaned


class VerificationDecisionForm(forms.Form):
    decision = forms.ChoiceField(choices=[("approved", "Approve"), ("rejected", "Reject")])
    reason = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={"rows": 3}))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("decision") == "rejected" and not cleaned.get("reason", "").strip():
            self.add_error("reason", "A reason is required when rejecting verification.")
        return cleaned


class OrganizationStatusForm(forms.Form):
    reason = forms.CharField(max_length=500, widget=forms.Textarea(attrs={"rows": 3}))


class BookingTransitionForm(forms.Form):
    status = forms.ChoiceField(choices=())
    reason = forms.CharField(max_length=500, required=False, widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, allowed_statuses=(), **kwargs):
        super().__init__(*args, **kwargs)
        labels = {
            "accepted": "Accept booking",
            "rejected": "Reject booking",
            "cancelled": "Cancel booking",
            "completed": "Mark completed",
        }
        self.fields["status"].choices = [(value, labels[value]) for value in allowed_statuses]

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("status") in {"rejected", "cancelled"} and not cleaned.get("reason", "").strip():
            self.add_error("reason", "A reason is required for this booking action.")
        return cleaned


class ListingDecisionForm(forms.Form):
    status = forms.ChoiceField(
        choices=[("published", "Publish"), ("paused", "Unpublish / pause"), ("archived", "Archive")]
    )
    reason = forms.CharField(max_length=500, widget=forms.Textarea(attrs={"rows": 3}))


class ListingCategoryForm(forms.ModelForm):
    class Meta:
        model = ListingCategory
        fields = ["name", "slug", "is_active"]


class ListingDestinationForm(forms.ModelForm):
    class Meta:
        model = ListingDestination
        fields = ["name", "region", "country"]


class ListingImageUploadForm(forms.Form):
    image = forms.ImageField()
    alt_text = forms.CharField(max_length=255, required=False)

    def clean_image(self):
        image = self.cleaned_data["image"]
        if image.size > 5 * 1024 * 1024:
            raise ValidationError("Images must be 5 MB or smaller.")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(image) as opened:
                    if opened.format not in {"JPEG", "PNG", "WEBP"}:
                        raise ValidationError("Use a JPEG, PNG, or WebP image.")
                    if opened.width * opened.height > 30_000_000:
                        raise ValidationError("Images must be no larger than 30 megapixels.")
                    opened.verify()
        except (OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
            raise ValidationError("The uploaded file is not a valid supported image.") from exc
        image.seek(0)
        return image
