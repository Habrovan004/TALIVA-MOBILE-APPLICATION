from django.db import migrations


def install_postgresql_triggers(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE FUNCTION bookings_history_reject_mutation() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'Booking history records are immutable';
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        cursor.execute(
            """
            CREATE TRIGGER bookings_history_no_update_delete
            BEFORE UPDATE OR DELETE ON bookings_bookingstatushistory
            FOR EACH ROW EXECUTE FUNCTION bookings_history_reject_mutation();
            """
        )


def remove_postgresql_triggers(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            "DROP TRIGGER IF EXISTS bookings_history_no_update_delete "
            "ON bookings_bookingstatushistory"
        )
        cursor.execute("DROP FUNCTION IF EXISTS bookings_history_reject_mutation()")


class Migration(migrations.Migration):
    dependencies = [("bookings", "0002_booking_reservations")]

    operations = [
        migrations.RunPython(install_postgresql_triggers, remove_postgresql_triggers),
    ]
