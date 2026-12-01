import secrets
from datetime import timedelta
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from .models import OTPCode, OTPRequestLock
from django.core.cache import cache
from django.db import transaction


OTP_EXPIRY_MINUTES = 2
MAX_ATTEMPTS = 5
RESEND_COOLDOWN_SECONDS = 60
MAX_REQUESTS = 3
REQUEST_WINDOW_MINUTES = 10
MAX_IP_REQUESTS = 10
IP_REQUEST_WINDOW_SECONDS = 600



def generate_otp(phone):
    with transaction.atomic():
        lock, created = OTPRequestLock.objects.get_or_create(
            phone=phone
        )

        OTPRequestLock.objects.select_for_update().get(
            pk=lock.pk
        )

        now = timezone.now()

        # محدودیت ۳ درخواست در ۱۰ دقیقه
        window_start = now - timedelta(
            minutes=REQUEST_WINDOW_MINUTES
        )

        recent_requests = OTPCode.objects.filter(
            phone=phone,
            created_at__gte=window_start
        ).count()

        if recent_requests >= MAX_REQUESTS:
            return None, "limit"

        # محدودیت ۶۰ ثانیه بین درخواست‌ها
        recent_code = OTPCode.objects.filter(
            phone=phone,
            created_at__gte=now - timedelta(
                seconds=RESEND_COOLDOWN_SECONDS
            )
        ).exists()

        if recent_code:
            return None, "cooldown"

        # غیرفعال کردن کدهای قبلی
        OTPCode.objects.filter(
            phone=phone,
            is_used=False
        ).update(is_used=True)

        # تولید کد تصادفی
        code = f"{secrets.randbelow(1_000_000):06d}"

        OTPCode.objects.create(
            phone=phone,
            code=make_password(code),
            expires_at=now + timedelta(
                minutes=OTP_EXPIRY_MINUTES
            )
        )

        return code, "success"


def verify_otp(phone, code):
    with transaction.atomic():
        otp = OTPCode.objects.select_for_update().filter(
            phone=phone,
            is_used=False
        ).order_by("-created_at").first()

        if not otp:
            return False

        if otp.expires_at <= timezone.now():
            otp.is_used = True
            otp.save(update_fields=["is_used"])
            return False

        if otp.attempts >= MAX_ATTEMPTS:
            otp.is_used = True
            otp.save(update_fields=["is_used"])
            return False

        otp.attempts += 1

        if check_password(code, otp.code):
            otp.is_used = True
            otp.save(update_fields=["attempts", "is_used"])
            return True

        if otp.attempts >= MAX_ATTEMPTS:
            otp.is_used = True

        otp.save(update_fields=["attempts", "is_used"])
        return False



def get_otp_expiry(phone):
    otp = OTPCode.objects.filter(
        phone=phone,
        is_used=False
    ).order_by("-created_at").first()

    if not otp:
        return None

    return otp.expires_at

def check_ip_rate_limit(ip):
    cache_key = f"otp_ip:{ip}"

    if cache.add(
        cache_key,
        1,
        timeout=IP_REQUEST_WINDOW_SECONDS
    ):
        return False

    requests = cache.incr(cache_key)

    return requests > MAX_IP_REQUESTS