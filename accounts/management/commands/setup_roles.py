from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db.models import Q

# نام گروه: (اپ‌ها با دسترسی کامل، اپ‌هایی که فقط دیدن و ویرایش دارند، فقط دیدن)
ROLES = {
    "مدیر فروشگاه": (["books"], ["orders"], ["payments"]),
    "مدیر انجمن": (["forum"], [], []),
    "مدیر محتوا": (["blog"], [], []),
    "مدیر آموزش": (["exercises"], [], []),
    "Support": ([], ["support"], []),  # نام این گروه در کد استفاده شده است
}


class Command(BaseCommand):
    help = "ساخت نقش‌های آماده‌ی ادمین"

    def handle(self, *args, **options):
        for name, (full, edit, view) in ROLES.items():
            group, _ = Group.objects.get_or_create(name=name)
            rule = Q(content_type__app_label__in=full)
            rule |= Q(content_type__app_label__in=edit) & (
                Q(codename__startswith="view_") | Q(codename__startswith="change_")
            )
            rule |= Q(content_type__app_label__in=view, codename__startswith="view_")
            if name == "Support":
                rule |= Q(content_type__app_label="support", codename__startswith="add_")
            # add تا دسترسی‌هایی که دستی به گروه داده‌اید پاک نشود
            group.permissions.add(*Permission.objects.filter(rule))
            self.stdout.write(f"{name}: {group.permissions.count()} دسترسی")
