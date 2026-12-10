from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from .forms import ContactMessageForm, FooterFeedbackForm
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
# Create your views here.


@require_http_methods(["GET", "POST"])
def about_contact(request):

    if request.method == "POST":

        # بررسی ورود کاربر
        if not request.user.is_authenticated:
            return JsonResponse({
                "success": False,
                "auth_required": True,
                "login_url": reverse("accounts:login"),
                "register_url": reverse("accounts:request_otp"),
            }, status=401)

        form = ContactMessageForm(request.POST)

        if form.is_valid():
            form.save()

            return JsonResponse({
                "success": True,
                "message": "پیام شما با موفقیت ارسال شد. از ارتباط شما سپاسگزاریم."
            })

        return JsonResponse({
            "success": False,
            "errors": form.errors
        }, status=400)

    form = ContactMessageForm()

    return render(
        request,
        "contact/about_contact.html",
        {
            "form": form,
            "contact_notice": None,
        }
    )



@login_required
@require_POST
def footer_feedback(request):
    form = FooterFeedbackForm(request.POST)

    if form.is_valid():
        feedback = form.save(commit=False)

        feedback.user = request.user
        feedback.name = request.user.full_name
        feedback.email = ""
        feedback.subject = "پیشنهاد یا انتقاد از سایت"

        feedback.save()

        messages.success(
            request,
            "پیشنهاد یا انتقاد شما با موفقیت ارسال شد. سپاسگزاریم."
        )
    else:
        messages.error(
            request,
            "متن پیام معتبر نیست. لطفاً حداقل ۱۰ کاراکتر وارد کنید."
        )

    next_url = request.META.get("HTTP_REFERER")

    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("home")

    return redirect(next_url)