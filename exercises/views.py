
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
from .services import get_user_exercise_progress
from django.db.models.functions import RowNumber
from django.http import JsonResponse
from django.urls import reverse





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
    exercises = exercises.filter(
        category__level=selected_level
    ).order_by('created_at', 'id')

    # شماره‌گذاری پیوسته تمرین‌ها در هر سطح
    exercises = exercises.annotate(
        exercise_number=Window(
            expression=RowNumber(),
            order_by=[
                F('created_at').asc(),
                F('id').asc(),
            ]
        )
    )

    # جست‌وجوی تمرین بر اساس شماره در سطح انتخاب‌شده
    exercise_number_search = request.GET.get(
        'exercise_number', ''
    ).strip()

    exercise_search_error = None

    if request.method == 'GET' and exercise_number_search:

        is_ajax = (
            request.headers.get('X-Requested-With')
            == 'XMLHttpRequest'
        )

        if (
            exercise_number_search.isdigit()
            and int(exercise_number_search) > 0
        ):
            found_exercise = exercises.filter(
                exercise_number=int(exercise_number_search)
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
        ('beginner', 'مقدماتی', 100),
        ('intermediate', 'متوسط', 200),
        ('advanced', 'پیشرفته', 300),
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

    # شماره تمرین در کل سطح خودش
    exercise.exercise_number = (
        Exercise.objects.filter(
            category__level=exercise.category.level,
            is_published=True,
            category__is_active=True,
        )
        .filter(
            Q(created_at__lt=exercise.created_at) |
            Q(
                created_at=exercise.created_at,
                id__lte=exercise.id,
            )
        )
        .count()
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

    try:
        with transaction.atomic():

            exercise = get_object_or_404(
                Exercise.objects.select_for_update().select_related('category'),
                slug=slug,
                is_published=True,
                category__is_active=True,
            )

            if not user_can_access_level(
                request.user,
                exercise.category.level
            ):
                messages.error(
                    request,
                    'شما هنوز به این سطح از تمرین‌ها دسترسی ندارید.'
                )
                return redirect(
                    'exercises:exercise_detail',
                    slug=slug
                )

            submission = (
                ExerciseSubmission.objects
                .select_for_update()
                .filter(
                    exercise=exercise,
                    user=request.user,
                )
                .first()
            )

            if submission and submission.status == 'approved':
                messages.error(
                    request,
                    'پاسخ شما قبلاً تأیید شده و قابل ویرایش نیست.'
                )
                return redirect(
                    'exercises:exercise_detail',
                    slug=slug
                )

            form = ExerciseSubmissionForm(
                request.POST,
                instance=submission,
            )

            if not form.is_valid():
                messages.error(
                    request,
                    'اطلاعات واردشده معتبر نیست. لطفاً فرم را بررسی کنید.'
                )
                return redirect(
                    'exercises:exercise_detail',
                    slug=slug
                )

            submission = form.save(commit=False)

            submission.exercise = exercise
            submission.user = request.user
            submission.status = 'pending'
            submission.awarded_points = 0
            submission.reviewed_by = None
            submission.reviewed_at = None

            submission.save()

            messages.success(
                request,
                'پاسخ شما با موفقیت ارسال شد و در انتظار بررسی مدیر است.'
            )

    except ValidationError as error:
        messages.error(request, str(error))

    return redirect(
        'exercises:exercise_detail',
        slug=slug
    )
