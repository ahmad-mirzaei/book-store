from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib import messages
from .forms import PhoneForm
from .models import User
from .otp import generate_otp, verify_otp, check_ip_rate_limit,get_otp_expiry
from django.views.decorators.http import require_POST
# Create your views here.


def request_otp(request):
    if request.user.is_authenticated:
        return redirect("home")
    if request.method == "POST":
        form = PhoneForm(request.POST)

        if form.is_valid():
            phone = form.cleaned_data["phone"]
            ip = request.META.get("REMOTE_ADDR")

            if check_ip_rate_limit(ip):
                messages.error(
                    request,
                        "تعداد درخواست‌ها از این IP بیش از حد مجاز است. لطفاً بعداً تلاش کنید."
                    )
                return render(
                    request,
                    "accounts/request_otp.html",
                    {"form": form}
                )
            code, status = generate_otp(phone)

        if status == "limit":
            messages.error(
                request,
                "حداکثر ۳ درخواست در ۱۰ دقیقه مجاز است. لطفاً بعداً تلاش کنید."
            )
            return render(
                request,
                "accounts/request_otp.html",
                {"form": form}
            )

        if status == "cooldown":
            messages.error(
                request,
                "لطفاً ۶۰ ثانیه برای درخواست کد جدید صبر کنید."
            )
            return render(
                request,
                "accounts/request_otp.html",
                {"form": form}
            )

            # فقط برای محیط توسعه؛ ارسال پیامک بعداً اضافه می‌شود.
        print(f"OTP for {phone}: {code}")

        request.session["otp_phone"] = phone
        return redirect("verify_otp")

    else:
        form = PhoneForm()

    return render(
        request,
        "accounts/request_otp.html",
        {"form": form}
    )


def verify_otp_view(request):
    if request.user.is_authenticated:
        return redirect("home")
    phone = request.session.get("otp_phone")

    if not phone:
        return redirect("request_otp")

    if request.method == "POST":
        code = request.POST.get("code", "").strip()

        if verify_otp(phone, code):
            try:
                user = User.objects.get(phone=phone)
            except User.DoesNotExist:
                user = User.objects.create_user(phone=phone)

            login(request, user)

            request.session.pop("otp_phone", None)

            messages.success(request, "با موفقیت وارد شدید.")
            return redirect("home")

        messages.error(request, "کد تأیید نامعتبر یا منقضی شده است.")
    expires_at = get_otp_expiry(phone)
    return render(
        request,
        "accounts/verify_otp.html",
        {
            "phone": phone,
            "expires_at": expires_at,
        }
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "با موفقیت از حساب خارج شدید.")
    return redirect("home")