"""Adds Dish.few_left: the admin marks that few servings are left ("¡Quedan pocos!" label)."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0002_import_legacy_data'),
    ]

    operations = [
        migrations.AddField(
            model_name='dish',
            name='few_left',
            field=models.BooleanField(default=False,
                                      help_text='Muestra la etiqueta "¡Quedan pocos!" a los clientes',
                                      verbose_name='quedan pocos'),
        ),
    ]
