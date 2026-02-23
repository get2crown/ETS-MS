# Generated migration for User.port_location field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_alter_user_department_alter_user_grade_level'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='port_location',
            field=models.CharField(
                choices=[
                    ('hq', 'Headquarters (HQ)'),
                    ('lpc', 'Lagos Port Complex (LPC)'),
                    ('tincan', 'Tincan Island Port Complex (TCIPC)'),
                    ('rivers', 'Rivers Port (RP)'),
                    ('delta', 'Delta Port (DP)'),
                    ('calabar', 'Calabar Port (CAL)'),
                    ('lekki', 'Lekki Port'),
                    ('flt', 'Federal Lighter Terminal Onne (FLT)'),
                    ('fot', 'Federal Ocean Terminal (FOT)'),
                    ('other', 'Other'),
                ],
                default='hq',
                help_text='Port location for port-level roles',
                max_length=50,
            ),
        ),
    ]
