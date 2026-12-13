
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import Ticket, TicketMessage
from .forms import TicketCreateForm, TicketUserReplyForm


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

            messages.success(
                request,
                f"تیکت شما با شماره {ticket.ticket_number} ثبت شد."
            )

            return redirect(
                "support:ticket_detail",
                ticket_number=ticket.ticket_number
            )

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

    if request.method == "POST":
        if ticket.status == Ticket.Status.CLOSED:
            messages.error(request, "این تیکت بسته شده و امکان ارسال پیام ندارد.")
            return redirect(
                "support:ticket_detail",
                ticket_number=ticket.ticket_number
            )

        form = TicketUserReplyForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                TicketMessage.objects.create(
                    ticket=ticket,
                    sender=request.user,
                    message=form.cleaned_data["message"],
                )

                ticket.status = Ticket.Status.IN_PROGRESS
                ticket.closed_at = None
                ticket.save(update_fields=[
                    "status", "closed_at", "updated_at"
                ])

            messages.success(request, "پیام شما با موفقیت ارسال شد.")

            return redirect(
                "support:ticket_detail",
                ticket_number=ticket.ticket_number
            )
    else:
        form = TicketUserReplyForm()

    TicketMessage.objects.filter(
        ticket=ticket,
        sender__is_staff=True,
        is_read=False,
    ).exclude(
        sender=request.user
    ).update(is_read=True)

    return render(
        request,
        "support/ticket_detail.html",
        {
            "ticket": ticket,
            "reply_form": form,
        }
    )