from datetime import timedelta

from django.conf import settings
import django.db.models.deletion
from django.db import migrations, models
from django.db.migrations.exceptions import IrreversibleError


def backfill_pending_expiry(apps, schema_editor):
    Booking = apps.get_model("bookings", "Booking")
    database = schema_editor.connection.alias
    for booking in Booking.objects.using(database).filter(
        status="pending", expires_at__isnull=True
    ).iterator():
        Booking.objects.using(database).filter(pk=booking.pk).update(
            expires_at=booking.created_at + timedelta(hours=24)
        )


def reverse_pending_expiry_backfill(apps, schema_editor):
    Booking = apps.get_model("bookings", "Booking")
    BookingStatusHistory = apps.get_model("bookings", "BookingStatusHistory")
    database = schema_editor.connection.alias
    if Booking.objects.using(database).filter(status="expired").exists():
        raise IrreversibleError(
            "Cannot roll back booking expiry after requests have been marked expired."
        )
    if BookingStatusHistory.objects.using(database).filter(actor__isnull=True).exists():
        raise IrreversibleError(
            "Cannot roll back system expiry history without losing its actor semantics."
        )


class Migration(migrations.Migration):
    dependencies = [
        ("bookings", "0001_initial"),
        ("marketplace", "0002_availability_reservations"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="booking",
            name="expires_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="booking",
            name="status",
            field=models.CharField(
                choices=[
                    ("pending", "Pending"),
                    ("accepted", "Accepted"),
                    ("completed", "Completed"),
                    ("rejected", "Rejected"),
                    ("expired", "Expired"),
                    ("cancelled", "Cancelled"),
                ],
                default="pending",
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="bookingstatushistory",
            name="actor",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="booking_status_changes",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(backfill_pending_expiry, reverse_pending_expiry_backfill),
    ]
