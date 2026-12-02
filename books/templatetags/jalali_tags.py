
import jdatetime
from django import template
from django.utils import timezone

register = template.Library()


@register.filter
def jalali_datetime(value):
    if not value:
        return ""

    if timezone.is_aware(value):
        value = timezone.localtime(value)

    jalali_date = jdatetime.datetime.fromgregorian(datetime=value)

    return jalali_date.strftime("%Y/%m/%d - %H:%M")
