from django.core.management.base import BaseCommand, CommandError

from bookings.services import expire_pending_bookings


class Command(BaseCommand):
    help = "Expire overdue pending booking requests and release reserved capacity."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=500)

    def handle(self, *args, **options):
        limit = options["limit"]
        if limit < 1:
            raise CommandError("--limit must be greater than zero.")
        expired = expire_pending_bookings(limit=limit)
        self.stdout.write(self.style.SUCCESS(f"Expired {expired} pending booking(s)."))
