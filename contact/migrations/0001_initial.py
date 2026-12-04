
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name='ContactMessage',
                    fields=[
                        ('id', models.BigAutoField(
                            auto_created=True,
                            primary_key=True,
                            serialize=False,
                            verbose_name='ID'
                        )),
                        ('name', models.CharField(
                            max_length=100,
                            verbose_name='نام و نام خانوادگی'
                        )),
                        ('email', models.EmailField(
                            max_length=254,
                            verbose_name='ایمیل'
                        )),
                        ('subject', models.CharField(
                            max_length=200,
                            verbose_name='موضوع پیام'
                        )),
                        ('message', models.TextField(
                            verbose_name='متن پیام'
                        )),
                        ('created_at', models.DateTimeField(
                            auto_now_add=True,
                            verbose_name='تاریخ ارسال'
                        )),
                        ('is_read', models.BooleanField(
                            default=False,
                            verbose_name='خوانده شده'
                        )),
                    ],
                    options={
                        'verbose_name': 'پیام تماس',
                        'verbose_name_plural': 'پیام‌های تماس',
                        'db_table': 'books_contactmessage',
                        'ordering': ['-created_at'],
                    },
                ),
            ],
        ),
    ]
