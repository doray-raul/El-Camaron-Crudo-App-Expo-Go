"""Empty migration, kept only so the migration chain stays the same (0001 -> 0002 -> 0003).

It used to copy the data of the old Spanish-named app ("catalogo") into the new tables.
That was a one-time step that already ran on the original database, so its code was removed.
On any database it does nothing.
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0001_initial'),
    ]

    operations = []
