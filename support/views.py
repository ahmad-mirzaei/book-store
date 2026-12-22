
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Ticket, TicketMessage
from .forms import TicketCreateForm, TicketUserReplyForm
from notifications.services import notify_staff


def is_ajax_request(request):
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


def get_form_errors(form):
    return {
        field: [error["message"] for error in errors]
        for field, errors in form.errors.get_json_data().items()
    }


@login_required
def ticket_list(request):
    tickets = Ticket.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    return render(
        request,
        "support/ticket_list.html",
        {"tickets": tickets}
    )



@login_required
def ticket_create(request):
    if request.method == "POST":
        form = TicketCreateForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                ticket = Ticket.objects.create(
                    user=request.user,
                    subject=form.cleaned_data["subject"],
                    category=form.cleaned_data["category"],
                )

                TicketMessage.objects.create(
                    ticket=ticket,
                    sender=request.user,
                    message=form.cleaned_data["message"],
                )

                notify_staff(
                    title="تیکت پشتیبانی جدید",
                    message=(
                        f"تیکت جدیدی با شماره {ticket.ticket_number} "
                        f"ثبت شده است: {ticket.subject}"
                    ),
                    notification_type="ticket_new",
                    target_url=reverse(
                        "admin:support_ticket_change",
                        args=[ticket.pk]
                    )
                )

            ticket_url = reverse(
                "support:ticket_detail",
                args=[ticket.ticket_number]
            )

            if is_ajax_request(request):
                return JsonResponse({
                    "success": True,
                    "message": (
                        f"تیکت شما با شماره {ticket.ticket_number} "
                        "با موفقیت ثبت شد."
                    ),
                    "ticket_number": ticket.ticket_number,
                    "ticket_url": ticket_url,
                })

            messages.success(
                request,
                f"تیکت شما با شماره {ticket.ticket_number} ثبت شد."
            )

            return redirect(
                "support:ticket_detail",
                ticket_number=ticket.ticket_number
            )

        # ارسال خطاهای اعتبارسنجی به AJAX
        if is_ajax_request(request):
            return JsonResponse({
                "success": False,
                "errors": {
                    field: [str(error) for error in errors]
                    for field, errors in form.errors.items()
                },
            }, status=400)

    else:
        form = TicketCreateForm()

    return render(
        request,
        "support/ticket_create.html",
        {"form": form}
    )


@login_required
def ticket_detail(request, ticket_number):
    ticket = get_object_or_404(
        Ticket.objects.prefetch_related("messages__sender"),
        ticket_number=ticket_number,
        user=request.user,
    )

    TicketMessage.objects.filter(
        ticket=ticket,
        sender__is_staff=True,
        is_read=False,
    ).exclude(
        sender=request.user
    ).update(is_read=True)

    if request.method == "POST":

        if ticket.status == Ticket.Status.CLOSED:

            error_message = (
                "این تیکت بسته شده و امکان ارسال پیام ندارد."
            )

            if is_ajax_request(request):
                return JsonResponse({
                    "success": False,
                    "message": error_message,
                }, status=400)

            messages.error(request, error_message)

            return redirect(
                "support:ticket_detail",
                ticket_number=ticket.ticket_number
            )

        form = TicketUserReplyForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                new_message = TicketMessage.objects.create(
                    ticket=ticket,
                    sender=request.user,
                    message=form.cleaned_data["message"],
                )

                ticket.status = Ticket.Status.IN_PROGRESS
                ticket.closed_at = None

                ticket.save(update_fields=[
                    "status",
                    "closed_at",
                    "updated_at",
                ])
                notify_staff(
                    title="پاسخ جدید در تیکت",
                    message=(
                        f"کاربر در تیکت {ticket.ticket_number} پیام جدیدی فرستاد."
                    ),
                    notification_type="ticket_reply",
                    target_url=reverse(
                        "admin:support_ticket_change",
                        args=[ticket.pk]
                    )
                )

            if is_ajax_request(request):

                message_html = render_to_string(
                    "support/partials/ticket_message.html",
                    {
                        "message": new_message,
                        "request": request,
                    }
                )

                return JsonResponse({
                    "success": True,
                    "message_html": message_html,
                    "message_count": ticket.messages.count(),
                    "status": ticket.status,
                    "status_display": ticket.get_status_display(),
                })

            messages.success(
                request,
                "پیام شما با موفقیت ارسال شد."
            )

            return redirect(
                "support:ticket_detail",
                ticket_number=ticket.ticket_number
            )

        if is_ajax_request(request):
            return JsonResponse({
                "success": False,
                "errors": get_form_errors(form),
            }, status=400)

    else:
        form = TicketUserReplyForm()

    return render(
        request,
        "support/ticket_detail.html",
        {
            "ticket": ticket,
            "reply_form": form,
        }
    )
