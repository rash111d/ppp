from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('order', '0002_order_user'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='status',
            field=models.CharField(choices=[('new', 'Новый'), ('completed', 'Завершён'), ('cancelled', 'Отменён')], db_index=True, default='new', max_length=20),
        ),
    ]
