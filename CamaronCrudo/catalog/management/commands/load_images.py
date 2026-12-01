"""Puts a photo on every dish and store product.

    python manage.py load_images            # only fills what has no photo yet
    python manage.py load_images --force    # replaces every photo again
    python manage.py load_images --offline  # does not use internet (store merch only)

Where the photos come from:
- Food (menu dishes and the "Camarón en Venta" products): real photos from Wikimedia Commons,
  all with a free license (CC0 / CC BY / CC BY-SA). They are downloaded once and saved in media/.
  The credits of every photo are written to media/CREDITOS_IMAGENES.md.
- Merch (t-shirts, caps, aprons, mugs, stickers...): mockups made with the business logo,
  stored in catalog/seed_images/store/ so they work without internet.

Every image is cropped to 4:3 (the shape of the cards in the app) and reduced to 1200x900 at most,
so it loads fast on a phone. If a download fails, a temporary image with the logo is used and
the next run tries again.
"""
import io
import urllib.request
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from PIL import Image, ImageOps

from catalog.models import Dish, Photo, Product

SEED_DIR = Path(__file__).resolve().parents[2] / 'seed_images'
PLACEHOLDER = SEED_DIR / 'sin-foto.jpg'
TEMP_MARK = '_temporal'
USER_AGENT = 'ElCamaronCrudoApp/1.0 (proyecto escolar Expo + Django; https://github.com/; admin@camaroncrudo.com)'

COMMONS = 'https://commons.wikimedia.org/wiki/File:'
THUMB = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/'
UPLOAD = 'https://upload.wikimedia.org/wikipedia/commons/'


def thumb(path, name):
    """URL of the 960 px version of a Commons file (path = 'a/ab', name = encoded file name)."""
    return f'{THUMB}{path}/{name}/960px-{name}'


def original(path, name):
    """URL of the original (full size) file on Wikimedia Commons (used when the 960 px version fails)."""
    return f'{UPLOAD}{path}/{name}'


# (model, name in the database, [urls to try in order], Commons page, author, license)
FOOD = [
    ('dish', 'Aguachile', [original('d/de', 'Aguachile_de_camar%C3%B3n%2C_Sonora%2C_M%C3%A9xico.jpg')],
     'Aguachile_de_camar%C3%B3n,_Sonora,_M%C3%A9xico.jpg', 'Betoknifes', 'CC BY-SA 4.0'),
    ('dish', 'Ceviche de pescado', [thumb('8/88', 'Ceviche_de_pescado_con_tostadas.jpg')],
     'Ceviche_de_pescado_con_tostadas.jpg', 'Wotancito', 'CC BY-SA 4.0'),
    ('dish', 'Carnitas', [thumb('e/e6', 'Carnitas_in_Mexico.jpg')],
     'Carnitas_in_Mexico.jpg', 'Tomascastelazo', 'CC BY-SA 4.0'),
    ('dish', 'Tostilokos', [original('7/75', 'Tostilocos.jpg')],
     'Tostilocos.jpg', 'RileyOne', 'CC BY-SA 2.0'),
    ('dish', 'Cuerito, trompa o combinado', [thumb('7/7b', 'CUERITOS_CON_SALSA_VALENTINA.jpg')],
     'CUERITOS_CON_SALSA_VALENTINA.jpg', 'Marlocanez', 'CC BY-SA 4.0'),
    ('dish', 'Aguachile Verde', [thumb('9/9f', 'Aguachile_verde.jpg')],
     'Aguachile_verde.jpg', 'Pequeño mar', 'CC BY-SA 4.0'),
    ('dish', 'Aguachile Rojo', [thumb('9/97', 'Aguachile%2C_Sinaloa_super_spicy_shrimp_and_fish.jpg')],
     'Aguachile,_Sinaloa_super_spicy_shrimp_and_fish.jpg', 'T.Tseng', 'CC BY 2.0'),
    ('dish', 'Aguachile Negro',
     [thumb('a/ac', 'Aguachile_contempor%C3%A1neo%2C_Mazatl%C3%A1n%2C_3_de_julio_de_2023.jpg')],
     'Aguachile_contempor%C3%A1neo,_Mazatl%C3%A1n,_3_de_julio_de_2023.jpg', 'El Nuevo Doge', 'CC0'),
    ('dish', 'Aguachile de Mango Habanero', [thumb('4/49', 'Ceviche_de_camar%C3%B3n_con_mango.jpg')],
     'Ceviche_de_camar%C3%B3n_con_mango.jpg', 'Pequeño mar', 'CC BY-SA 4.0'),
    ('dish', 'Aguachile Mixto',
     [thumb('8/8c', 'Aguachile_contempor%C3%A1neo%2C_Mazatl%C3%A1n%2C_3_de_julio_de_2023_05.jpg')],
     'Aguachile_contempor%C3%A1neo,_Mazatl%C3%A1n,_3_de_julio_de_2023_05.jpg', 'El Nuevo Doge', 'CC0'),
    ('dish', 'Aguachile de Callo', [original('6/61', 'Scallops_Ceviche_%282746950706%29.jpg')],
     'Scallops_Ceviche_(2746950706).jpg', 'Ryan Snyder', 'CC BY 2.0'),
    ('dish', 'Aguachile Diablo', [thumb('1/19', 'Aguachile_en_Molcajete.jpg')],
     'Aguachile_en_Molcajete.jpg', 'Kelpgreen.D', 'CC BY-SA 4.0'),
    ('dish', 'Ceviche de camarón', [thumb('d/d2', 'Tostada_de_ceviche_de_camar%C3%B3n.jpg')],
     'Tostada_de_ceviche_de_camar%C3%B3n.jpg', 'Kelpgreen.D', 'CC BY-SA 4.0'),
    ('dish', 'Ceviche mixto', [original('9/99', 'Ceviche_mixto_callao.jpg')],
     'Ceviche_mixto_callao.jpg', 'Jorge Gobbi', 'CC BY 2.0'),
    ('dish', 'Tostada de pulpo', [thumb('a/a8', 'Tostada_de_pulpo_%2821785900941%29.jpg')],
     'Tostada_de_pulpo_(21785900941).jpg', 'T.Tseng', 'CC BY 2.0'),
    ('dish', 'Coctel de camarón', [thumb('6/63', 'Coctel_de_camaron.jpg')],
     'Coctel_de_camaron.jpg', 'MrXYZ9x', 'CC BY-SA 4.0'),
    ('dish', 'Campechano', [thumb('8/80', 'Coctel_campechano.jpg')],
     'Coctel_campechano.jpg', 'Wotancito', 'CC BY-SA 4.0'),
    ('dish', 'Camarones a la diabla',
     [thumb('3/3e', 'Los_Molcajetes_Bar_%26_Grill_-_March_2023_-_Sarah_Stierch_06.jpg')],
     'Los_Molcajetes_Bar_%26_Grill_-_March_2023_-_Sarah_Stierch_06.jpg', 'Sarah Stierch (Missvain)', 'CC BY 4.0'),
    ('dish', 'Camarones empanizados', [thumb('d/d4', 'Breaded_shrimp_%2813020170974%29.jpg')],
     'Breaded_shrimp_(13020170974).jpg', 'jeffreyw', 'CC BY 2.0'),
    ('dish', 'Camarones al ajillo', [thumb('6/65', 'Gambas_al_ajillo.jpg')],
     'Gambas_al_ajillo.jpg', 'Javier Lastras', 'CC BY 2.0'),
    ('dish', 'Michelada', [thumb('b/b2', 'Michelada_mexicana.jpg')],
     'Michelada_mexicana.jpg', 'Martintoy', 'CC BY-SA 3.0'),
    ('dish', 'Clamato preparado', [original('c/c7', 'Caesar_cocktail.jpg')],
     'Caesar_cocktail.jpg', 'R. Love', 'CC BY 2.0'),
    ('dish', 'Agua de jamaica', [thumb('5/55', 'A_glass_of_hibiscus_tea_01.jpg')],
     'A_glass_of_hibiscus_tea_01.jpg', 'claralieu', 'CC BY 2.0'),
    ('dish', 'Agua de pepino y limón', [thumb('d/d6', 'Cucumber_Lemonade_1_2017-07-20.jpg')],
     'Cucumber_Lemonade_1_2017-07-20.jpg', 'FASTILY', 'CC BY-SA 4.0'),
    ('dish', 'Cerveza', [thumb('f/f7', 'Corona_bottles.jpg')],
     'Corona_bottles.jpg', 'Klaas van Buiten', 'CC BY-SA 4.0'),
    ('dish', 'Refresco', [thumb('3/32', 'Jarritos_glass_bottle_%28Mexico%29.jpg')],
     'Jarritos_glass_bottle_(Mexico).jpg', 'Andrej Shadura', 'CC0'),

    ('product', 'Camarón crudo pelado', [thumb('c/c2', 'Raw_shrimp.jpg')],
     'Raw_shrimp.jpg', 'Fumikas Sagisavas', 'CC0'),
    ('product', 'Camarón con cabeza',
     [thumb('8/85', 'DSCF0624_A_pile_of_fresh_raw_shrimp_glistening_with_moisture_ready_for_cooking.jpg')],
     'DSCF0624_A_pile_of_fresh_raw_shrimp_glistening_with_moisture_ready_for_cooking.jpg', 'PattayaPatrol', 'CC BY-SA 4.0'),
    ('product', 'Camarón cocido', [thumb('a/ad', 'Cooked_shrimp.jpg')],
     'Cooked_shrimp.jpg', 'Fumikas Sagisavas', 'CC0'),
    ('product', 'Salsa Macha de la Casa', [thumb('1/15', 'Salsa_macha.jpg')],
     'Salsa_macha.jpg', 'BurseraLinanoe', 'CC BY-SA 4.0'),
    ('product', 'Kit Aguachile en Casa', [thumb('c/c5', 'Aguachile_y_coctel_de_camarones.jpg')],
     'Aguachile_y_coctel_de_camarones.jpg', 'Photo.MarioVG', 'CC BY-SA 4.0'),
]

# Extra photos for the gallery of the detail screen: (model, name, description, url, page, author, license)
GALLERY = [
    ('dish', 'Aguachile', 'Aguachile estilo Mazatlán',
     thumb('1/1a', 'Aguachile_contempor%C3%A1neo%2C_Mazatl%C3%A1n%2C_3_de_julio_de_2023_03.jpg'),
     'Aguachile_contempor%C3%A1neo,_Mazatl%C3%A1n,_3_de_julio_de_2023_03.jpg', 'El Nuevo Doge', 'CC0'),
    ('dish', 'Aguachile Verde', 'Aguachiles servidos', original('4/41', 'Aguachiles.jpg'),
     'Aguachiles.jpg', 'Daisygarcia28', 'CC BY-SA 4.0'),
    ('dish', 'Coctel de camarón', 'Coctel en copa', thumb('3/3c', 'C%C3%B3ctel_de_camar%C3%B3n.jpg'),
     'C%C3%B3ctel_de_camar%C3%B3n.jpg', 'German matus', 'CC BY-SA 4.0'),
    ('dish', 'Tostada de pulpo', 'Tostadas de pulpo', thumb('4/47', 'Tostadas_de_pulpo_%2833084922784%29.jpg'),
     'Tostadas_de_pulpo_(33084922784).jpg', 'T.Tseng', 'CC BY 2.0'),
    ('dish', 'Ceviche de camarón', 'Ceviche de camarón en plato',
     thumb('0/0f', 'Ceviche_de_camar%C3%B3n_ecuatoriano.jpg'),
     'Ceviche_de_camar%C3%B3n_ecuatoriano.jpg', 'Ceibos', 'CC BY-SA 4.0'),
    ('dish', 'Michelada', 'Michelada escarchada', thumb('3/39', 'Michelada_Cocktail.jpg'),
     'Michelada_Cocktail.jpg', 'Will Shenton', 'CC BY-SA 3.0'),
    ('product', 'Camarón crudo pelado', 'Camarón limpio',
     thumb('9/92', 'Shrimp_%28peeled%29_copy_%2851299192699%29.jpg'),
     'Shrimp_(peeled)_copy_(51299192699).jpg', 'Texas Sea Grant', 'CC BY 2.0'),
]

MODELS = {'dish': Dish, 'product': Product}
MAX_SIZE = (1200, 900)


def to_card_jpeg(raw: bytes) -> bytes:
    """Center-crops to 4:3, reduces to 1200x900 at most and returns a JPEG (well under the 2 MB limit)."""
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
    width, height = image.size
    target = 4 / 3
    if width / height > target:
        new_width = int(height * target)
        left = (width - new_width) // 2
        image = image.crop((left, 0, left + new_width, height))
    else:
        new_height = int(width / target)
        top = (height - new_height) // 3  # a bit above the center: plates are usually lower in the photo
        image = image.crop((0, top, width, top + new_height))
    image.thumbnail(MAX_SIZE, Image.LANCZOS)
    out = io.BytesIO()
    image.save(out, 'JPEG', quality=84, optimize=True, progressive=True)
    return out.getvalue()


def download(url: str) -> bytes:
    """Downloads a URL and returns its bytes (used only for the Wikimedia photos)."""
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(request, timeout=40) as response:
        return response.read()


def has_real_image(field) -> bool:
    """True if the image field points to a file that exists and is not a temporary placeholder."""
    if not field or not field.name or TEMP_MARK in field.name:
        return False
    return Path(settings.MEDIA_ROOT, field.name).exists()


class Command(BaseCommand):
    """Management command: Django runs handle() when "python manage.py load_images" is typed."""
    help = 'Pone foto a todos los platillos y productos (descarga de Wikimedia Commons + mercancía con el logo)'

    def add_arguments(self, parser):
        """Options of the command: --force and --offline."""
        parser.add_argument('--force', action='store_true', help='Reemplaza también las fotos que ya existen')
        parser.add_argument('--offline', action='store_true', help='No descarga nada, solo usa las imágenes locales')

    def handle(self, *args, force=False, offline=False, **kwargs):
        """1) merch mockups with the logo, 2) food photos from Commons, 3) extra gallery photos, then the credits."""
        self.force, self.offline = force, offline
        self.done = self.skipped = self.failed = 0

        # 1) Merch: local mockups with the logo
        for product in Product.objects.all():
            local = SEED_DIR / 'store' / f'{slugify(product.name)}.jpg'
            if local.exists():
                self.assign(product, 'image', local.read_bytes(), f'{slugify(product.name)}.jpg', product.name)

        # 2) Food: photos from Wikimedia Commons
        for kind, name, urls, *_ in FOOD:
            obj = MODELS[kind].objects.filter(name=name).first()
            if obj is None:
                continue
            if has_real_image(obj.image) and not force:
                self.skipped += 1
                continue
            raw = None if offline else self.try_urls(urls, name)
            if raw:
                self.assign(obj, 'image', raw, f'{slugify(name)}.jpg', name)
            elif not has_real_image(obj.image):
                # Temporary image with the logo so the card never looks empty; the next run retries
                self.assign(obj, 'image', PLACEHOLDER.read_bytes(), f'{slugify(name)}{TEMP_MARK}.jpg', name, temp=True)

        # 3) Gallery: a few extra photos for the detail screen
        if not offline:
            for kind, name, description, url, *_ in GALLERY:
                obj = MODELS[kind].objects.filter(name=name).first()
                if obj is None or Photo.objects.filter(**{kind: obj, 'description': description}).exists():
                    continue
                raw = self.try_urls([url], f'{name} (galería)')
                if raw:
                    photo = Photo(**{kind: obj, 'description': description})
                    photo.image.save(f'{slugify(name)}-galeria.jpg', ContentFile(to_card_jpeg(raw)), save=True)
                    self.done += 1

        self.write_credits()
        style = self.style.SUCCESS if not self.failed else self.style.WARNING
        self.stdout.write(style(
            f'Imágenes listas: {self.done} nuevas, {self.skipped} ya estaban, {self.failed} no se pudieron descargar.'))
        if self.failed:
            self.stdout.write('Las que fallaron tienen una imagen temporal con el logo. '
                              'Revisa tu internet y vuelve a correr: python manage.py load_images')

    def try_urls(self, urls, label):
        """Tries each URL in order until one downloads; returns its bytes or None."""
        for url in urls:
            try:
                return download(url)
            except Exception as error:  # noqa: BLE001 - any network problem: try the next one
                last_error = error
        self.failed += 1
        self.stdout.write(self.style.WARNING(f'  No se pudo descargar la foto de "{label}": {last_error}'))
        return None

    def assign(self, obj, field_name, raw, filename, label, temp=False):
        """Saves the image in the model field (cropped to 4:3), deletes the old file and counts the result."""
        field = getattr(obj, field_name)
        if has_real_image(field) and not self.force and not temp:
            self.skipped += 1
            return
        old_name = field.name if field else None
        try:
            content = to_card_jpeg(raw)
        except Exception as error:  # noqa: BLE001 - a broken file should not stop the whole run
            self.failed += 1
            self.stdout.write(self.style.WARNING(f'  La imagen de "{label}" no es válida: {error}'))
            return
        field.save(filename, ContentFile(content), save=True)
        # Removes the previous file so media/ does not fill up with copies
        if old_name and old_name != field.name:
            old_path = Path(settings.MEDIA_ROOT, old_name)
            if old_path.exists() and (TEMP_MARK in old_name or self.force):
                old_path.unlink()
        if not temp:
            self.done += 1
            self.stdout.write(f'  OK  {label}')

    def write_credits(self):
        """Writes media/CREDITOS_IMAGENES.md with the author and license of every photo."""
        lines = ['# Créditos de las imágenes', '',
                 'Fotos de comida: Wikimedia Commons, con licencia libre. '
                 'Imágenes de mercancía: hechas con el logo de El Camarón Crudo.', '',
                 '| Platillo / producto | Autor | Licencia | Fuente |', '|---|---|---|---|']
        for _kind, name, _urls, page, author, license_name in FOOD:
            lines.append(f'| {name} | {author} | {license_name} | {COMMONS}{page} |')
        for _kind, name, description, _url, page, author, license_name in GALLERY:
            lines.append(f'| {name} ({description}) | {author} | {license_name} | {COMMONS}{page} |')
        Path(settings.MEDIA_ROOT).mkdir(parents=True, exist_ok=True)
        Path(settings.MEDIA_ROOT, 'CREDITOS_IMAGENES.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
