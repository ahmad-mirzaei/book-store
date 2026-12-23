
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render, redirect
from django.views.decorators.http import require_POST
from django.db import transaction
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Case, When, IntegerField,Count, Q, Window, F
from forum.views import get_forum_sidebar_data

from .forms import ExerciseSubmissionForm
from .models import Exercise, ExerciseCategory, ExerciseSubmission
from .services import LEVEL_THRESHOLDS, get_user_exercise_progress
from django.db.models.functions import RowNumber
from django.http import JsonResponse
from django.urls import reverse
from notifications.services import notify_staff




VALID_LEVELS = ['beginner', 'intermediate', 'advanced']


def get_accessible_levels(user):
    """
    تعیین سطح‌های قابل دسترسی کاربر.
    سطح مقدماتی برای همه باز است.
    """

    accessible_levels = {
        'beginner': True,
        'intermediate': False,
        'advanced': False,
    }

    if not user.is_authenticated:
        return accessible_levels

    progress_data = get_user_exercise_progress(user)
    progress = progress_data['progress']

    accessible_levels['intermediate'] = progress.intermediate_unlocked
    accessible_levels['advanced'] = progress.advanced_unlocked

    return accessible_levels


def user_can_access_level(user, level):
    return get_accessible_levels(user).get(level, False)



def exercise_list(request):

    # تمرین‌های منتشرشده و سطح‌های فعال
    exercises = Exercise.objects.filter(
        is_published=True,
        category__is_active=True,
    ).select_related('category')

    # دسته‌بندی‌ها با ترتیب سطح‌ها
    categories = ExerciseCategory.objects.filter(
        is_active=True
    ).order_by(
        Case(
            When(level='beginner', then=1),
            When(level='intermediate', then=2),
            When(level='advanced', then=3),
            output_field=IntegerField(),
        )
    )

    # آمار کل تمرین‌ها
    exercise_stats = Exercise.objects.filter(
        is_published=True,
        category__is_active=True,
    ).aggregate(
        total=Count('id'),
        beginner=Count('id', filter=Q(category__level='beginner')),
        intermediate=Count('id', filter=Q(category__level='intermediate')),
        advanced=Count('id', filter=Q(category__level='advanced')),
    )

    # آمار پاسخ‌های ارسال‌شده و تأییدشده
    submission_stats = ExerciseSubmission.objects.filter(
        exercise__is_published=True,
        exercise__category__is_active=True,
    ).aggregate(
        total=Count('id'),
        approved=Count('id', filter=Q(status='approved')),
    )

    # سطح انتخاب‌شده
    selected_level = request.GET.get('level')

    if selected_level not in VALID_LEVELS:
        selected_level = 'beginner'

    # فیلتر تمرین‌ها بر اساس سطح انتخاب‌شده
    # جدیدترین تمرین‌ها در ابتدای فهرست
    exercises = exercises.filter(
        category__level=selected_level
    ).order_by('-created_at', '-id')

    # جست‌وجوی تمرین بر اساس شماره ثابت در سطح انتخاب‌شده
    exercise_number_search = request.GET.get(
        'exercise_number', ''
    ).strip()

    exercise_search_error = None

    if exercise_number_search:

        is_ajax = (
            request.headers.get('X-Requested-With')
            == 'XMLHttpRequest'
        )

        if (
            exercise_number_search.isdigit()
            and int(exercise_number_search) > 0
        ):

            found_exercise = exercises.filter(
                number=int(exercise_number_search)
            ).first()

            if found_exercise:

                detail_url = reverse(
                    'exercises:exercise_detail',
                    kwargs={'slug': found_exercise.slug}
                )

                if is_ajax:
                    return JsonResponse({
                        'success': True,
                        'url': detail_url,
                    })

                return redirect(detail_url)

            exercise_search_error = (
                'تمرینی با این شماره در سطح انتخاب‌شده پیدا نشد.'
            )

        else:
            exercise_search_error = (
                'لطفاً یک شماره تمرین معتبر وارد کنید.'
            )

        if is_ajax:
            return JsonResponse({
                'success': False,
                'error': exercise_search_error,
            }, status=400)

    # وضعیت دسترسی کاربر
    accessible_levels = get_accessible_levels(request.user)

    # دریافت امتیازهای کاربر
    progress_data = None

    if request.user.is_authenticated:
        progress_data = get_user_exercise_progress(request.user)

    scores = (
        progress_data['scores']
        if progress_data
        else {
            'beginner': 0,
            'intermediate': 0,
            'advanced': 0,
        }
    )

    # اطلاعات پیشرفت سه سطح
    progress_levels = []

    level_settings = [
        ('beginner', 'مقدماتی', LEVEL_THRESHOLDS['beginner']),
        ('intermediate', 'متوسط', LEVEL_THRESHOLDS['intermediate']),
        ('advanced', 'پیشرفته', LEVEL_THRESHOLDS['advanced']),
    ]

    for level, title, threshold in level_settings:

        score = scores[level]

        progress_levels.append({
            'level': level,
            'title': title,
            'score': score,
            'threshold': threshold,
            'percentage': min(
                int(score / threshold * 100),
                100
            ),
            'remaining': max(
                threshold - score,
                0
            ),
        })

    # صفحه‌بندی
    paginator = Paginator(exercises, 10)

    page_obj = paginator.get_page(
        request.GET.get('page')
    )

    # تعیین دسترسی هر تمرین
    for exercise in page_obj:
        exercise.can_access = accessible_levels.get(
            exercise.category.level,
            False
        )

    # ۱۰ کاربر برتر بر اساس تعداد تمرین‌های یکتای تأییدشده
    top_exercise_solvers = (
        ExerciseSubmission.objects.filter(
            status='approved',
            user_id__isnull=False,
            exercise__is_published=True,
            exercise__category__is_active=True,
        )
        .values(
            'user_id',
            'user__full_name',
            'user__profile_image',
        )
        .annotate(
            solved_count=Count(
                'exercise_id',
                distinct=True
            )
        )
        .order_by('-solved_count', 'user__full_name')[:10]
    )

    # اطلاعات ارسالی به قالب
    context = {
        'exercises': page_obj,
        'page_obj': page_obj,
        'categories': categories,
        'selected_level': selected_level,
        'accessible_levels': accessible_levels,
        'progress_data': progress_data,
        'progress_levels': progress_levels,

        'exercise_stats': exercise_stats,
        'submission_stats': submission_stats,
        'top_exercise_solvers': top_exercise_solvers,

        'exercise_search_error': exercise_search_error,
        'exercise_number_search': exercise_number_search,
    }

    context.update(get_forum_sidebar_data())

    return render(
        request,
        'exercises/exercise_list.html',
        context
    )


def exercise_detail(request, slug):

    exercise = get_object_or_404(
        Exercise.objects.select_related('category'),
        slug=slug,
        is_published=True,
        category__is_active=True,
    )

    # بررسی دسترسی کاربر به سطح تمرین
    can_access_exercise = user_can_access_level(
        request.user,
        exercise.category.level
    )

    submission = None
    form = ExerciseSubmissionForm()

    if can_access_exercise and request.user.is_authenticated:

        submission = ExerciseSubmission.objects.filter(
            exercise=exercise,
            user=request.user,
        ).first()

        if submission:
            form = ExerciseSubmissionForm(instance=submission)

    # آمار کل تمرین‌ها
    exercise_stats = Exercise.objects.filter(
        is_published=True,
        category__is_active=True,
    ).aggregate(
        total=Count('id'),
        beginner=Count(
            'id',
            filter=Q(category__level='beginner')
        ),
        intermediate=Count(
            'id',
            filter=Q(category__level='intermediate')
        ),
        advanced=Count(
            'id',
            filter=Q(category__level='advanced')
        ),
    )

    # آمار پاسخ‌های ارسالی و تأییدشده
    submission_stats = ExerciseSubmission.objects.filter(
        exercise__is_published=True,
        exercise__category__is_active=True,
    ).aggregate(
        total=Count('id'),
        approved=Count('id', filter=Q(status='approved')),
    )

    # ۱۰ کاربر برتر بر اساس تعداد تمرین‌های یکتای تأییدشده
    top_exercise_solvers = (
        ExerciseSubmission.objects.filter(
            status='approved',
            user_id__isnull=False,
            exercise__is_published=True,
            exercise__category__is_active=True,
        )
        .values(
            'user_id',
            'user__full_name',
            'user__profile_image',
        )
        .annotate(
            solved_count=Count(
                'exercise_id',
                distinct=True
            )
        )
        .order_by('-solved_count', 'user__full_name')[:10]
    )

    context = {
        'exercise': exercise,
        'submission': submission,
        'form': form,
        'can_access_exercise': can_access_exercise,
        'exercise_stats': exercise_stats,
        'submission_stats': submission_stats,
        'top_exercise_solvers': top_exercise_solvers,
    }

    context.update(get_forum_sidebar_data())

    return render(
        request,
        'exercises/exercise_detail.html',
        context
    )



@login_required
@require_POST
def submit_exercise(request, slug):

    is_ajax = (
        request.headers.get('X-Requested-With')
        == 'XMLHttpRequest'
    )

    def respond_error(message, status=400, errors=None):

        if is_ajax:
            data = {
                'success': False,
                'message': message,
            }

            if errors is not None:
                data['errors'] = errors

            return JsonResponse(data, status=status)

        messages.error(request, message)

        return redirect(
            'exercises:exercise_detail',
            slug=slug,
        )

    try:
        with transaction.atomic():

            exercise = get_object_or_404(
                Exercise.objects.select_for_update().select_related(
                    'category'
                ),
                slug=slug,
                is_published=True,
                category__is_active=True,
            )

            # بررسی دسترسی کاربر به سطح تمرین
            if not user_can_access_level(
                request.user,
                exercise.category.level,
            ):
                return respond_error(
                    'شما هنوز به این سطح از تمرین‌ها دسترسی ندارید.',
                    status=403,
                )

            # دریافت پاسخ قبلی کاربر
            submission = (
                ExerciseSubmission.objects
                .select_for_update()
                .filter(
                    exercise=exercise,
                    user=request.user,
                )
                .first()
            )

            # پاسخ تأییدشده قابل ویرایش نیست
            if submission and submission.status == 'approved':
                return respond_error(
                    'پاسخ شما قبلاً تأیید شده و قابل ویرایش نیست.',
                    status=403,
                )

            form = ExerciseSubmissionForm(
                request.POST,
                instance=submission,
            )

            if not form.is_valid():

                errors = {
                    field: [
                        str(error)
                        for error in error_list
                    ]
                    for field, error_list in form.errors.items()
                }

                return respond_error(
                    'لطفاً خطاهای فرم را برطرف کنید.',
                    status=400,
                    errors=errors,
                )

            # ذخیره پاسخ
            submission = form.save(commit=False)

            submission.exercise = exercise
            submission.user = request.user
            submission.status = 'pending'
            submission.awarded_points = 0
            submission.rejection_reason = ''
            submission.reviewed_by = None
            submission.reviewed_at = None

            submission.save()
            
            notify_staff(
                title="راه‌حل تمرین در انتظار بررسی",
                message=(
                    f"راه‌حلی برای تمرین «{exercise.title}» "
                    "منتظر بررسی است."
                ),
                notification_type="exercise_pending",
                target_url=reverse(
                    "admin:exercises_exercisesubmission_change",
                    args=[submission.pk]
                ),
            )

        success_message = (
            'پاسخ شما با موفقیت ارسال شد و در انتظار بررسی مدیر است.'
        )

        if is_ajax:
            return JsonResponse({
                'success': True,
                'message': success_message,
            })

        return redirect(
            'exercises:exercise_detail',
            slug=slug,
        )

    except ValidationError as error:

        error_messages = (
            error.messages
            if hasattr(error, 'messages')
            else [str(error)]
        )

        return respond_error(
            'اطلاعات واردشده معتبر نیست: '
            + ' '.join(error_messages),
            status=400,
        )

    except Exception:
        import logging

        logging.getLogger(__name__).exception(
            'Exercise submission failed.'
        )

        return respond_error(
            'در هنگام ثبت پاسخ خطایی رخ داد. لطفاً دوباره تلاش کنید.',
            status=500,
        )
