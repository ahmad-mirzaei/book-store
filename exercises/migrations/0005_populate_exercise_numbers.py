from django.db import migrations


def populate_exercise_numbers(apps, schema_editor):
    Exercise = apps.get_model('exercises', 'Exercise')
    db_alias = schema_editor.connection.alias

    category_ids = list(
        Exercise.objects.using(db_alias)
        .order_by()
        .values_list('category_id', flat=True)
        .distinct()
    )

    for category_id in category_ids:
        exercise_ids = list(
            Exercise.objects.using(db_alias)
            .filter(category_id=category_id)
            .order_by('created_at', 'id')
            .values_list('id', flat=True)
        )

        for number, exercise_id in enumerate(exercise_ids, start=1):
            Exercise.objects.using(db_alias).filter(
                id=exercise_id
            ).update(number=number)


class Migration(migrations.Migration):

    dependencies = [
        ('exercises', '0004_alter_exercise_options_exercise_number_and_more'),
    ]

    operations = [
        migrations.RunPython(
            populate_exercise_numbers,
            migrations.RunPython.noop
        ),
    ]