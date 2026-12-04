
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('books', '0011_contactmessage'),
        ('contact', '0001_initial'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.DeleteModel(
                    name='ContactMessage',
                ),
            ],
        ),
    ]
