"""python manage.py create_db -> creates the PostgreSQL database of the project if it does not exist yet.

PostgreSQL does not create the database by itself (SQLite did, because it was just a file).
This command connects to the default "postgres" database of the server with the user and password
of the .env file and runs CREATE DATABASE. After it, "python manage.py migrate" creates the tables.
It can be run many times: if the database already exists it does nothing.
"""
import psycopg
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from psycopg import sql


class Command(BaseCommand):
    help = 'Creates the PostgreSQL database configured in .env if it does not exist.'

    def handle(self, *args, **options):
        db = settings.DATABASES['default']
        try:
            # autocommit is required: CREATE DATABASE cannot run inside a transaction
            with psycopg.connect(dbname='postgres', user=db['USER'], password=db['PASSWORD'],
                                 host=db['HOST'], port=db['PORT'], autocommit=True) as conn:
                exists = conn.execute('SELECT 1 FROM pg_database WHERE datname = %s', [db['NAME']]).fetchone()
                if exists:
                    self.stdout.write(f'La base de datos "{db["NAME"]}" ya existe.')
                    return
                conn.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(db['NAME'])))
                self.stdout.write(self.style.SUCCESS(f'Base de datos "{db["NAME"]}" creada.'))
        except psycopg.OperationalError as error:
            raise CommandError(
                'No se pudo conectar a PostgreSQL. Revisa que el servicio esté encendido y que '
                f'DB_USER / DB_PASSWORD del archivo .env sean correctos.\nDetalle: {error}')
