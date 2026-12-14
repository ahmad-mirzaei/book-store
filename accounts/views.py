
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate, get_user_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.db import IntegrityError
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from .forms import (
    PhoneForm,
    SetPasswordForm,
    LoginForm,
    RegistrationForm,
    ProfileForm,
)
from .otp import (
    generate_otp,
    verify_otp,
    check_ip_rate_limit,
    get_otp_expiry,
)

User = get_user_model()


def request_otp(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = PhoneForm(request.POST)

        if form.is_valid():
            phone = form.cleaned_data["phone"]

            if User.objects.filter(phone=phone).exists():
                messages.error(
                    request,
                    "این شماره تلفن قبلاً ثبت‌نام کرده است. لطفاً وارد حساب خود شوید."
                )
                return render(
                    request,
                    "accounts/request_otp.html",
                    {"form": form}
                )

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
                    "حداکثر ۳ درخواست در ۱۰ دقیقه مجاز است."
                )

            elif status == "cooldown":
                messages.error(
                    request,
                    "لطفاً ۶۰ ثانیه برای درخواست کد جدید صبر کنید."
                )

            else:
                print(f"OTP for {phone}: {code}")

                next_url = request.POST.get("next") or request.GET.get("next")

                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()}
                ):
                    request.session["registration_next"] = next_url
                else:
                    request.session.pop("registration_next", None)

                request.session["otp_phone"] = phone
                request.session["otp_purpose"] = "registration"

                return redirect("accounts:verify_otp")

    else:
        form = PhoneForm()

    return render(
        request,
        "accounts/request_otp.html",
        {"form": form}
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "با موفقیت از حساب خارج شدید.")
    return redirect("home")


def verify_otp_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    phone = request.session.get("otp_phone")

    if not phone:
        return redirect("accounts:request_otp")

    if request.method == "POST":
        code = request.POST.get("code", "").strip()

        if verify_otp(phone, code):
            purpose = request.session.pop("otp_purpose", None)
            request.session.pop("otp_phone", None)

            request.session.cycle_key()

            if purpose == "password_reset":
                request.session["reset_verified_phone"] = phone
                request.session["reset_verified_at"] = timezone.now().timestamp()

                return redirect("accounts:password_reset_confirm")

            if purpose != "registration":
                return redirect("accounts:request_otp")

            if User.objects.filter(phone=phone).exists():
                messages.error(
                    request,
                    "این شماره قبلاً ثبت‌نام کرده است."
                )
                return redirect("accounts:request_otp")

            request.session["verified_phone"] = phone
            request.session["verified_at"] = timezone.now().timestamp()

            return redirect("accounts:set_password")

        messages.error(
            request,
            "کد تأیید نامعتبر یا منقضی شده است."
        )

    expires_at = get_otp_expiry(phone)

    return render(
        request,
        "accounts/verify_otp.html",
        {
            "phone": phone,
            "expires_at": expires_at,
        }
    )


def set_password_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    phone = request.session.get("verified_phone")
    verified_at = request.session.get("verified_at")

    if not phone or not verified_at:
        return redirect("accounts:request_otp")

    now = timezone.now().timestamp()

    if now < verified_at or now - verified_at > 300:
        request.session.pop("verified_phone", None)
        request.session.pop("verified_at", None)

        messages.error(
            request,
            "مهلت تأیید شماره به پایان رسیده است. لطفاً دوباره اقدام کنید."
        )
        return redirect("accounts:request_otp")

    if request.method == "POST":
        form = RegistrationForm(request.POST)

        if form.is_valid():
            try:
                user = User.objects.create_user(
                    phone=phone,
                    password=form.cleaned_data["password1"],
                    full_name=(
                        form.cleaned_data["first_name"] + " " +
                        form.cleaned_data["last_name"]
                    ).strip(),
                )

            except IntegrityError:
                messages.error(
                    request,
                    "این شماره موبایل قبلاً ثبت‌نام کرده است."
                )
                request.session.pop("verified_phone", None)
                request.session.pop("verified_at", None)

                return redirect("accounts:request_otp")

            request.session.pop("verified_phone", None)
            request.session.pop("verified_at", None)

            login(
                request,
                user,
                backend="django.contrib.auth.backends.ModelBackend"
            )

            messages.success(
                request,
                "ثبت‌نام با موفقیت انجام شد."
            )

            next_url = request.session.get("registration_next")

            if next_url:
                return redirect("accounts:edit_profile")

            return redirect("home")

    else:
        form = RegistrationForm()

    return render(
        request,
        "accounts/set_password.html",
        {"form": form}
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    next_url = request.POST.get("next") or request.GET.get("next")

    if request.method == "POST":
        form = LoginForm(request.POST)

        if form.is_valid():
            phone = form.cleaned_data["phone"]
            password = form.cleaned_data["password"]

            user = authenticate(
                request,
                phone=phone,
                password=password
            )

            if user is not None:
                login(request, user)

                messages.success(
                    request,
                    "با موفقیت وارد شدید."
                )

                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()}
                ):
                    return redirect(next_url)

                return redirect("home")

            messages.error(
                request,
                "شماره موبایل یا رمز عبور اشتباه است."
            )

    else:
        form = LoginForm()

    return render(
        request,
        "accounts/login.html",
        {"form": form}
    )


def password_reset_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    form = PhoneForm()

    if request.method == "POST":
        form = PhoneForm(request.POST)

        if form.is_valid():
            phone = form.cleaned_data["phone"]
            ip = request.META.get("REMOTE_ADDR")

            if check_ip_rate_limit(ip):
                messages.error(
                    request,
                    "تعداد درخواست‌ها بیش از حد مجاز است. لطفاً بعداً تلاش کنید."
                )

            else:
                user_exists = User.objects.filter(
                    phone=phone
                ).exists()

                if user_exists:
                    code, status = generate_otp(phone)

                    if status == "success":
                        print(f"Password reset OTP for {phone}: {code}")

                        request.session["otp_phone"] = phone
                        request.session["otp_purpose"] = "password_reset"

                        return redirect("accounts:verify_otp")

                messages.info(
                    request,
                    "اگر حساب کاربری با این شماره وجود داشته باشد، کد تأیید برای شما ارسال خواهد شد."
                )

    return render(
        request,
        "accounts/request_otp.html",
        {"form": form}
    )


def password_reset_confirm_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    phone = request.session.get("reset_verified_phone")
    verified_at = request.session.get("reset_verified_at")

    if not phone or not verified_at:
        return redirect("accounts:password_reset")

    now = timezone.now().timestamp()

    if now < verified_at or now - verified_at > 300:
        request.session.pop("reset_verified_phone", None)
        request.session.pop("reset_verified_at", None)

        messages.error(
            request,
            "مهلت تأیید شماره به پایان رسیده است. لطفاً دوباره اقدام کنید."
        )

        return redirect("accounts:password_reset")

    if request.method == "POST":
        form = SetPasswordForm(request.POST)

        if form.is_valid():
            user = User.objects.filter(phone=phone).first()

            if not user:
                request.session.pop("reset_verified_phone", None)
                request.session.pop("reset_verified_at", None)

                messages.error(
                    request,
                    "حساب کاربری پیدا نشد. لطفاً دوباره اقدام کنید."
                )

                return redirect("accounts:password_reset")

            user.set_password(form.cleaned_data["password1"])
            user.save(update_fields=["password"])

            request.session.pop("reset_verified_phone", None)
            request.session.pop("reset_verified_at", None)

            messages.success(
                request,
                "رمز عبور با موفقیت تغییر کرد."
            )

            return redirect("accounts:login")

    else:
        form = SetPasswordForm()

    return render(
        request,
        "accounts/password_reset_confirm.html",
        {"form": form}
    )


def lockout_view(request, credentials=None, *args, **kwargs):
    is_admin = request.path.startswith("/admin/")

    return render(
        request,
        "accounts/lockout.html",
        {
            "is_admin": is_admin,
        },
        status=429
    )


@login_required
def edit_profile(request):
    if request.method == "POST":
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=request.user
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "اطلاعات پروفایل با موفقیت ذخیره شد."
            )

            next_url = request.session.pop("registration_next", None)

            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)

            return redirect("accounts:edit_profile")

    else:
        form = ProfileForm(instance=request.user)

    return render(
        request,
        "accounts/edit_profile.html",
        {"form": form}
    )


@login_required
def change_password_view(request):

    if request.method == "POST":
        form = PasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if form.is_valid():
            user = form.save()

            # جلوگیری از خروج کاربر پس از تغییر رمز
            update_session_auth_hash(request, user)

            messages.success(
                request,
                "رمز عبور با موفقیت تغییر کرد."
            )

            return redirect("accounts:change_password")

    else:
        form = PasswordChangeForm(user=request.user)

    return render(
        request,
        "accounts/change_password.html",
        {"form": form}
    )