"""Create sample categories and products with generated placeholder photos.

Usage:  python manage.py seed_demo          (skips if products already exist)
        python manage.py seed_demo --reset  (deletes existing products first)
Replace these with real products from /admin/ when you are ready.
"""
import io

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from shop.models import Category, Product, ProductImage, ProductSize

FONT_CANDIDATES = [
    "arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
]


def font(size):
    for name in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def make_image(bg, fg, number, title, variant):
    w, h = 800, 1000
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    if variant == 1:  # second photo: split panel
        d.rectangle([0, h * 0.55, w, h], fill=fg)
        bg, fg = fg, bg
    f_big, f_small = font(520 if len(number) < 3 else 380), font(34)
    bbox = d.textbbox((0, 0), number, font=f_big)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((w - tw) / 2 - bbox[0], (h - th) / 2 - bbox[1] - 40), number, font=f_big, fill=fg)
    d.text((48, h - 84), title.upper(), font=f_small, fill=fg if variant == 0 else bg)
    d.text((48, 44), "FIT WORLD", font=f_small, fill=fg if variant == 0 else bg)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=84)
    return ContentFile(buf.getvalue())


CATEGORIES = [("Hoodies", "hoodies"), ("Jerseys", "jerseys"), ("T-Shirts", "t-shirts"), ("Joggers", "joggers"), ("Caps", "caps")]

# name, category slug, price, compare price, bg, fg, number, sizes
PRODUCTS = [
    ("Varsity Red Hoodie", "hoodies", 1499, 1999, "#B3202B", "#F4F4F5", "27", "M L XL XXL"),
    ("Midnight Navy Hoodie", "hoodies", 1599, None, "#1B2A4A", "#E6E8EB", "804", "S M L XL"),
    ("Ash Grey Oversized Hoodie", "hoodies", 1399, 1799, "#A9AFB8", "#14161B", "11", "M L XL"),
    ("Street Jersey 27", "jerseys", 899, 1199, "#B3202B", "#FFFFFF", "27", "S M L XL XXL"),
    ("Street Jersey 804", "jerseys", 899, None, "#1B2A4A", "#FFFFFF", "804", "S M L XL"),
    ("Court Jersey 09", "jerseys", 949, 1249, "#E6E8EB", "#1B2A4A", "09", "M L XL"),
    ("Boxy Tee Black", "t-shirts", 599, 799, "#14161B", "#E6E8EB", "FW", "S M L XL XXL"),
    ("Boxy Tee White", "t-shirts", 599, None, "#F6F7F8", "#B3202B", "FW", "S M L XL"),
    ("Graphic Tee 11", "t-shirts", 649, 849, "#1B2A4A", "#F6F7F8", "11", "M L XL"),
    ("Everyday Jogger Black", "joggers", 999, 1299, "#14161B", "#A9AFB8", "01", "M L XL XXL"),
    ("Everyday Jogger Grey", "joggers", 999, None, "#A9AFB8", "#1B2A4A", "02", "S M L XL"),
    ("Fit World Cap Red", "caps", 399, 499, "#B3202B", "#F6F7F8", "FW", "One size"),
    ("Fit World Cap Navy", "caps", 399, None, "#1B2A4A", "#F6F7F8", "FW", "One size"),
    ("Fit World Cap Black", "caps", 399, 499, "#14161B", "#B3202B", "FW", "One size"),
]


class Command(BaseCommand):
    help = "Create demo categories and products"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing products first")

    def handle(self, *args, **opts):
        if opts["reset"]:
            Product.objects.all().delete()
        elif Product.objects.exists():
            self.stdout.write("Products already exist. Use --reset to replace them.")
            return
        cats = {}
        for i, (name, slug) in enumerate(CATEGORIES):
            cats[slug], _ = Category.objects.get_or_create(slug=slug, defaults={"name": name, "order": i})
        for i, (name, cat, price, compare, bg, fg, num, sizes) in enumerate(PRODUCTS):
            p = Product.objects.create(
                category=cats[cat], name=name, price=price, compare_price=compare,
                is_featured=i in (0, 3, 6),
                description=(
                    f"{name} from Fit World. Soft, durable fabric with a clean streetwear fit.\n"
                    "Replace this text and the sample photos from the admin panel."
                ),
            )
            for pos in range(2):
                pi = ProductImage(product=p, position=pos)
                pi.image.save(f"{p.slug}-{pos}.jpg", make_image(bg, fg, num, name, pos), save=True)
            labels = [sizes] if sizes in {"Free size", "One size"} else sizes.split()
            for lab in labels:
                ProductSize.objects.create(product=p, label=lab, stock=2 if (i + len(lab)) % 7 == 0 else 8)
        self.stdout.write(self.style.SUCCESS(f"Created {len(PRODUCTS)} demo products."))
