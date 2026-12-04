from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from django.contrib import messages

from .forms import ContactMessageForm

# Create your views here.


@require_http_methods(["GET", "POST"])
def about_contact(request):
    if request.method == "POST":
        form = ContactMessageForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "پیام شما با موفقیت ارسال شد. از ارتباط شما سپاسگزاریم."
            )

            return redirect("about_contact")

        messages.error(
            request,
            "لطفاً اطلاعات فرم را بررسی و دوباره ارسال کنید."
        )

    else:
        form = ContactMessageForm()

    return render(
        request,
        "contact/about_contact.html",
        {"form": form}
    )



