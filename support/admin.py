
from django.contrib import admin, messages
from django.db import transaction
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join

from unfold.admin import ModelAdmin

from .models import Ticket, TicketMessage
from .forms import TicketReplyForm
from notifications.services import create_notification


@admin.register(Ticket)
class TicketAdmin(ModelAdmin):

    change_form_template = "admin/support/ticket/change_form.html"
    
    def is_support_user(self, request):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Support").exists()
        )

    def has_module_permission(self, request):
        return (
            self.is_support_user(request)
            and request.user.has_perm("support.view_ticket")
        )

    def has_view_permission(self, request, obj=None):
        return (
            self.is_support_user(request)
            and (
                request.user.has_perm("support.view_ticket")
                or request.user.has_perm("support.change_ticket")
            )
        )

    def has_change_permission(self, request, obj=None):
        return (
            self.is_support_user(request)
            and request.user.has_perm("support.change_ticket")
        )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        if not self.is_support_user(request):
            return queryset.none()

        return queryset

    list_display = (
        "ticket_number",
        "subject",
        "user",
        "category",
        "assigned_to",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "category",
        "created_at",
    )

    search_fields = (
        "ticket_number",
        "subject",
        "user__phone",
    )

    readonly_fields = (
        "ticket_number",
        "created_at",
        "updated_at",
        "closed_at",
        "conversation",
    )

    fields = (
        "ticket_number",
        "user",
        "subject",
        "category",
        "assigned_to",
        "status",
        "created_at",
        "updated_at",
        "closed_at",
        "conversation",
    )

    list_per_page = 20

    actions = (
        "mark_in_progress",
        "mark_answered",
        "mark_waiting_user",
        "close_tickets",
        "reopen_tickets",
    )

    def get_urls(self):
        urls = super().get_urls()

        custom_urls = [
            path(
                "<path:object_id>/reply/",
                self.admin_site.admin_view(self.reply_view),
                name="support_ticket_reply",
            ),
        ]

        return custom_urls + urls

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        extra_context["reply_form"] = TicketReplyForm()

        return super().change_view(
            request,
            object_id,
            form_url,
            extra_context=extra_context,
        )

    def reply_view(self, request, object_id):

        ticket = get_object_or_404(
            Ticket,
            pk=object_id
        )

        if not self.has_change_permission(request, ticket):
            return self.admin_site.login(request)

        if request.method != "POST":
            return HttpResponseRedirect(
                reverse("admin:support_ticket_change", args=[ticket.pk])
            )

        if ticket.status == Ticket.Status.CLOSED:
            messages.error(
                request,
                "این تیکت بسته شده است. ابتدا آن را بازگشایی کنید."
            )
            return HttpResponseRedirect(
                reverse("admin:support_ticket_change", args=[ticket.pk])
            )

        form = TicketReplyForm(request.POST)

        if form.is_valid():
            with transaction.atomic():

                TicketMessage.objects.create(
                    ticket=ticket,
                    sender=request.user,
                    message=form.cleaned_data["message"],
                )

                ticket.status = Ticket.Status.WAITING_USER
                ticket.closed_at = None

                if ticket.assigned_to is None:
                    ticket.assigned_to = request.user

                ticket.save(update_fields=[
                    "status",
                    "assigned_to",
                    "closed_at",
                    "updated_at",
                ])
                
                create_notification(
                    recipient=ticket.user,
                    title="پاسخ جدید پشتیبانی",
                    message=f"پشتیبان به تیکت شماره {ticket.ticket_number} پاسخ داده است.",
                    notification_type="ticket_reply",
                    target_url=reverse(
                        "support:ticket_detail",
                        kwargs={"ticket_number": ticket.ticket_number}
                    )
                )

            messages.success(
                request,
                "پاسخ شما با موفقیت برای کاربر ثبت شد."
            )

        else:
            messages.error(
                request,
                "متن پاسخ معتبر نیست. لطفاً حداقل ۲ کاراکتر وارد کنید."
            )

        return HttpResponseRedirect(
            reverse("admin:support_ticket_change", args=[ticket.pk])
        )

    @admin.display(description="تاریخچه مکالمات")
    def conversation(self, obj):

        if not obj:
            return "مکالمه‌ای وجود ندارد."

        ticket_messages = obj.messages.select_related(
            "sender"
        ).order_by("created_at")

        if not ticket_messages.exists():
            return format_html(
                '<div class="ticket-empty">{}</div>',
                "هنوز پیامی ثبت نشده است."
            )

        return format_html_join(
            "",
            """
            <div class="ticket-message {0}">
                <div class="ticket-message-header">
                    <strong>{1}</strong>
                    <span>{2}</span>
                </div>
                <div class="ticket-message-body">{3}</div>
            </div>
            """,
            (
                (
                    "ticket-message--staff" if message.sender.is_staff
                    else "ticket-message--user",
                    message.sender.full_name or message.sender.phone,
                    timezone.localtime(message.created_at).strftime(
                        "%Y/%m/%d - %H:%M"
                    ),
                    message.message,
                )
                for message in ticket_messages
            ),
        )

    @admin.action(description="تغییر وضعیت به در حال بررسی")
    def mark_in_progress(self, request, queryset):
        queryset.update(
            status=Ticket.Status.IN_PROGRESS,
            closed_at=None,
        )

    @admin.action(description="تغییر وضعیت به پاسخ داده شده")
    def mark_answered(self, request, queryset):
        queryset.update(
            status=Ticket.Status.ANSWERED,
            closed_at=None,
        )

    @admin.action(description="تغییر وضعیت به منتظر پاسخ کاربر")
    def mark_waiting_user(self, request, queryset):
        queryset.update(
            status=Ticket.Status.WAITING_USER,
            closed_at=None,
        )

    @admin.action(description="بستن تیکت‌های انتخاب‌شده")
    def close_tickets(self, request, queryset):
        queryset.update(
            status=Ticket.Status.CLOSED,
            closed_at=timezone.now(),
        )

    @admin.action(description="بازگشایی تیکت‌ها")
    def reopen_tickets(self, request, queryset):
        queryset.update(
            status=Ticket.Status.IN_PROGRESS,
            closed_at=None,
        )


@admin.register(TicketMessage)
class TicketMessageAdmin(ModelAdmin):

    list_display = (
        "ticket",
        "sender",
        "created_at",
        "is_read",
    )

    list_filter = (
        "is_read",
        "created_at",
    )

    search_fields = (
        "ticket__ticket_number",
        "ticket__subject",
        "sender__phone",
        "message",
    )

    readonly_fields = (
        "ticket",
        "sender",
        "message",
        "created_at",
        "is_read",
    )

    def is_support_user(self, request):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Support").exists()
        )

    def has_module_permission(self, request):
        return (
            self.is_support_user(request)
            and request.user.has_perm("support.view_ticketmessage")
        )

    def has_view_permission(self, request, obj=None):
        return (
            self.is_support_user(request)
            and request.user.has_perm("support.view_ticketmessage")
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        if not self.is_support_user(request):
            return queryset.none()

        return queryset