from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("marketplace", "0002_availability_reservations")]

    operations = [
        migrations.AddField(
            model_name="listingavailability",
            name="start_time",
            field=models.TimeField(blank=True, null=True),
        ),
    ]
