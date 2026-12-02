from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import OTPCode


class Command(BaseCommand):
    help = "Delete expired OTP codes"

    def handle(self, *args, **options):
        deleted, details = OTPCode.objects.filter(
            expires_at__lte=timezone.now()
        ).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully deleted {deleted} expired OTP records."
            )
        )