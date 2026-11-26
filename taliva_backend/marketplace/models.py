from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from operators.models import OperatorOrganization, OperatorVerification


class ListingCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ListingDestination(models.Model):
    name = models.CharField(max_length=150)
    region = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default="Tanzania")

    class Meta:
        ordering = ["country", "region", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "region", "country"],
                name="unique_listing_destination",
            )
        ]

    def __str__(self):
        return f"{self.name}, {self.region}"


class Listing(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        PAUSED = "paused", "Paused"
        ARCHIVED = "archived", "Archived"

    organization = models.ForeignKey(
        OperatorOrganization,
        on_delete=models.PROTECT,
        related_name="listings",
    )
    category = models.ForeignKey(
        ListingCategory,
        on_delete=models.PROTECT,
        related_name="listings",
    )
    destinations = models.ManyToManyField(
        ListingDestination,
        related_name="listings",
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    currency = models.CharField(max_length=3, default="TZS")
    duration_hours = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gt=Decimal("0")),
                name="listing_price_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(capacity__gte=1),
                name="listing_capacity_positive",
            ),
        ]

    def clean(self):
        super().clean()
        if self.currency.upper() != "TZS":
            raise ValidationError({"currency": "The initial market supports TZS only."})
        if self.pk and self.availability.filter(total_capacity__gt=self.capacity).exists():
            raise ValidationError(
                {
                    "capacity": "Listing capacity cannot be lower than an availability "
                    "period's total."
                }
            )
        if self.status == self.Status.PUBLISHED:
            if self.organization.status == OperatorOrganization.Status.SUSPENDED:
                raise ValidationError(
                    {"status": "Suspended organizations cannot publish listings."}
                )
            verification = getattr(self.organization, "verification", None)
            if verification is None or verification.status != OperatorVerification.Status.APPROVED:
                raise ValidationError(
                    {"status": "Only verified operator organizations may publish listings."}
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class ListingImage(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(upload_to="listing_images/")
    alt_text = models.CharField(max_length=255, blank=True)
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["listing", "position"],
                name="unique_listing_image_position",
            )
        ]


class ListingAvailability(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name="availability",
    )
    start_date = models.DateField()
    start_time = models.TimeField(blank=True, null=True)
    end_date = models.DateField()
    total_capacity = models.PositiveIntegerField()
    available_capacity = models.PositiveIntegerField()

    class Meta:
        ordering = ["start_date", "end_date"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F("start_date")),
                name="availability_end_not_before_start",
            ),
            models.CheckConstraint(
                condition=models.Q(total_capacity__gte=1),
                name="availability_total_capacity_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(available_capacity__gte=0),
                name="availability_remaining_capacity_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(available_capacity__lte=models.F("total_capacity")),
                name="availability_remaining_not_over_total",
            ),
            models.UniqueConstraint(
                fields=["listing", "start_date", "end_date"],
                name="unique_listing_availability_period",
            ),
        ]

    def clean(self):
        super().clean()
        if self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date cannot be before start date."})
        if self.total_capacity > self.listing.capacity:
            raise ValidationError(
                {"total_capacity": "Availability cannot exceed listing capacity."}
            )
        if self.available_capacity > self.total_capacity:
            raise ValidationError(
                {"available_capacity": "Remaining capacity cannot exceed total capacity."}
            )

    def save(self, *args, **kwargs):
        if self._state.adding and not self.total_capacity:
            self.total_capacity = self.available_capacity
        self.full_clean()
        return super().save(*args, **kwargs)
