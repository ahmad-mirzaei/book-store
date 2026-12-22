
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from .models import ExerciseSubmission, UserExerciseProgress
from notifications.services import create_notification


LEVEL_THRESHOLDS = {
    'beginner': 200,
    'intermediate': 400,
    'advanced': 600,
}


def get_user_exercise_progress(user):

    progress, _ = UserExerciseProgress.objects.get_or_create(
        user=user
    )

    scores = {
        'beginner': 0,
        'intermediate': 0,
        'advanced': 0,
    }

    approved_scores = (
        ExerciseSubmission.objects
        .filter(
            user=user,
            status='approved',
        )
        .values('exercise__category__level')
        .annotate(total=Sum('awarded_points'))
    )

    for item in approved_scores:
        level = item['exercise__category__level']

        if level in scores:
            scores[level] = item['total'] or 0

    # باز شدن دائمی سطح متوسط
    if scores['beginner'] >= LEVEL_THRESHOLDS['beginner']:
        progress.intermediate_unlocked = True

    # باز شدن دائمی سطح پیشرفته
    if (
        progress.intermediate_unlocked
        and scores['intermediate'] >= LEVEL_THRESHOLDS['intermediate']
    ):
        progress.advanced_unlocked = True

    # فعال شدن جایزه نهایی
    if (
        progress.advanced_unlocked
        and scores['advanced'] >= LEVEL_THRESHOLDS['advanced']
    ):
        progress.final_reward_unlocked = True

    progress.save()

    return {
        'progress': progress,
        'scores': scores,
        'thresholds': LEVEL_THRESHOLDS,
    }


@transaction.atomic
def approve_submission(submission_id, reviewer):

    if not reviewer.is_authenticated or not (
        reviewer.is_staff or reviewer.is_superuser
    ):
        raise PermissionError('فقط مدیر اجازه تأیید پاسخ را دارد.')

    submission = (
        ExerciseSubmission.objects
        .select_for_update()
        .select_related('exercise', 'user')
        .get(pk=submission_id)
    )

    if submission.status == 'approved':
        raise ValidationError('این پاسخ قبلاً تأیید شده است.')

    if submission.status != 'pending':
        raise ValidationError(
            'فقط پاسخ‌های در انتظار بررسی قابل تأیید هستند.'
        )

    submission.status = 'approved'
    submission.rejection_reason = ''
    submission.awarded_points = submission.exercise.points
    submission.reviewed_by = reviewer
    submission.reviewed_at = timezone.now()

    submission.save()

    # محاسبه امتیازها و بررسی بازشدن سطح‌های بعدی
    get_user_exercise_progress(submission.user)

    # اعلان تأیید پاسخ
    create_notification(
        recipient=submission.user,
        title='پاسخ تمرین شما تأیید شد',
        message=(
            f'پاسخ شما برای تمرین «{submission.exercise.title}» '
            f'تأیید شد و {submission.awarded_points} امتیاز دریافت کردید.'
        ),
        notification_type='exercise_approved',
        target_url=reverse(
            'exercises:exercise_detail',
            kwargs={'slug': submission.exercise.slug}
        ),
    )

    return submission
