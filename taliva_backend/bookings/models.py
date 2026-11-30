from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from marketplace.models import Listing, ListingAvailability


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        COMPLETED = "completed", "Completed"
        REJECTED = "rejected", "Rejected"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentStatus(models.TextChoices):
        NOT_REQUIRED = "not_required", "Not required"
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    listing = models.ForeignKey(
        Listing,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    availability = models.ForeignKey(
        ListingAvailability,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    participant_count = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.NOT_REQUIRED,
    )
    price_snapshot = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="TZS")
    expires_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(participant_count__gte=1),
                name="booking_participant_count_positive",
            ),
        ]

    def clean(self):
        super().clean()
        if self.currency != "TZS":
            raise ValidationError({"currency": "The initial market supports TZS only."})
        if self.participant_count < 1:
            raise ValidationError({"participant_count": "At least one participant is required."})
        if self.listing_id and self.availability_id:
            if self.availability.listing_id != self.listing_id:
                raise ValidationError(
                    {"availability": "Availability must belong to the selected listing."}
                )
            if self.participant_count > self.availability.available_capacity:
                raise ValidationError(
                    {"participant_count": "Participant count exceeds availability capacity."}
                )

    def transition_to(self, new_status, actor, reason=""):
        allowed = {
            self.Status.PENDING: {
                self.Status.ACCEPTED,
                self.Status.REJECTED,
                self.Status.CANCELLED,
            },
            self.Status.ACCEPTED: {self.Status.COMPLETED, self.Status.CANCELLED},
            self.Status.COMPLETED: set(),
            self.Status.REJECTED: set(),
            self.Status.EXPIRED: set(),
            self.Status.CANCELLED: set(),
        }
        if new_status not in allowed[self.status]:
            raise ValidationError(
                {"status": f"Cannot transition booking from {self.status} to {new_status}."}
            )

        from .services import transition_booking

        updated = transition_booking(self.pk, new_status, actor, reason)
        self.status = updated.status
        self.updated_at = updated.updated_at


class BookingParticipant(models.Model):
    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name="participants",
    )
    full_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)


class BookingStatusHistory(models.Model):
    booking = models.ForeignKey(
        Booking,
        on_delete=models.PROTECT,
        related_name="status_history",
    )
    previous_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="booking_status_changes",
        blank=True,
        null=True,
    )
    reason = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class QuerySet(models.QuerySet):
        def bulk_update(self, objs, fields, batch_size=None):
            raise RuntimeError("Booking history records are immutable.")

        def update(self, **kwargs):
            raise RuntimeError("Booking history records are immutable.")

        def delete(self):
            raise RuntimeError("Booking history records cannot be deleted.")

    objects = QuerySet.as_manager()

    class Meta:
        ordering = ["created_at"]

    def save(self, *args, **kwargs):
        if self.pk:
            raise RuntimeError("Booking history records are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Booking history records cannot be deleted.")
