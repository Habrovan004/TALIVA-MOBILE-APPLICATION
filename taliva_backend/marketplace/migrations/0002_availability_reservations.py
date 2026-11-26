from django.db import migrations, models
from django.db.models import Sum


def initialize_availability_reservations(apps, schema_editor):
    ListingAvailability = apps.get_model("marketplace", "ListingAvailability")
    Booking = apps.get_model("bookings", "Booking")
    database = schema_editor.connection.alias

    for availability in ListingAvailability.objects.using(database).all().iterator():
        total_capacity = availability.available_capacity
        reserved = (
            Booking.objects.using(database)
            .filter(availability_id=availability.pk, status__in=("pending", "accepted"))
            .aggregate(total=Sum("participant_count"))["total"]
            or 0
        )
        if reserved > total_capacity:
            raise RuntimeError(
                "Cannot migrate booking reservations: availability "
                f"{availability.pk} has {reserved} active participants but only "
                f"{total_capacity} configured slots. Reconcile this record and retry."
            )
        ListingAvailability.objects.using(database).filter(pk=availability.pk).update(
            total_capacity=total_capacity,
            available_capacity=total_capacity - reserved,
        )


def restore_legacy_availability(apps, schema_editor):
    ListingAvailability = apps.get_model("marketplace", "ListingAvailability")
    database = schema_editor.connection.alias
    ListingAvailability.objects.using(database).all().update(
        available_capacity=models.F("total_capacity")
    )


class Migration(migrations.Migration):
    dependencies = [
        ("bookings", "0001_initial"),
        ("marketplace", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="listingavailability",
            name="total_capacity",
            field=models.PositiveIntegerField(null=True),
        ),
        migrations.RemoveConstraint(
            model_name="listingavailability",
            name="availability_capacity_positive",
        ),
        migrations.RunPython(
            initialize_availability_reservations,
            restore_legacy_availability,
        ),
        migrations.AlterField(
            model_name="listingavailability",
            name="total_capacity",
            field=models.PositiveIntegerField(),
        ),
        migrations.AddConstraint(
            model_name="listingavailability",
            constraint=models.CheckConstraint(
                condition=models.Q(("total_capacity__gte", 1)),
                name="availability_total_capacity_positive",
            ),
        ),
        migrations.AddConstraint(
            model_name="listingavailability",
            constraint=models.CheckConstraint(
                condition=models.Q(("available_capacity__gte", 0)),
                name="availability_remaining_capacity_nonnegative",
            ),
        ),
        migrations.AddConstraint(
            model_name="listingavailability",
            constraint=models.CheckConstraint(
                condition=models.Q(("available_capacity__lte", models.F("total_capacity"))),
                name="availability_remaining_not_over_total",
            ),
        ),
    ]
