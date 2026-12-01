import secrets
from datetime import timedelta

from django.db import models, transaction
from django.db.models import F
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

SIZE_CHOICES = [(s, s) for s in ["28", "30", "32", "34", "36", "38", "40", "42", "XS", "S", "M", "L", "XL", "XXL", "3XL", "One size", "Free size"]]
SIZE_ORDER = [s for s, _ in SIZE_CHOICES]


class Category(models.Model):
    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True)
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers appear first")

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("shop:category", args=[self.slug])


class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def with_related(self):
        return self.select_related("category").prefetch_related("images", "sizes")


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=160)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField(help_text="Selling price in rupees")
    compare_price = models.PositiveIntegerField(
        null=True, blank=True, help_text="Old price in rupees (optional, shows a discount)"
    )
    is_active = models.BooleanField(default=True, help_text="Untick to hide from the shop")
    is_featured = models.BooleanField(default=False, help_text="Show on the home page hero")
    created = models.DateTimeField(auto_now_add=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "product"
            slug, n = base, 2
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("shop:product", args=[self.slug])

    # Uses prefetched data when available, so list pages stay fast.
    @property
    def image_list(self):
        return list(self.images.all())

    @property
    def main_image(self):
        imgs = self.image_list
        return imgs[0] if imgs else None

    @property
    def hover_image(self):
        imgs = self.image_list
        return imgs[1] if len(imgs) > 1 else None

    @property
    def size_list(self):
        sizes = list(self.sizes.all())
        sizes.sort(key=lambda s: SIZE_ORDER.index(s.label) if s.label in SIZE_ORDER else 99)
        return sizes

    @property
    def has_size_selection(self):
        return self.category.slug != "caps"

    @property
    def in_stock(self):
        return any(s.stock > 0 for s in self.sizes.all())

    @property
    def is_new(self):
        return self.created >= timezone.now() - timedelta(days=21)

    @property
    def discount_percent(self):
        if self.compare_price and self.compare_price > self.price:
            return round((self.compare_price - self.price) * 100 / self.compare_price)
        return 0


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/")
    position = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers appear first")

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.product.name} photo {self.position}"


class ProductSize(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="sizes")
    label = models.CharField(max_length=20, choices=SIZE_CHOICES)
    stock = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("product", "label")]

    def __str__(self):
        return f"{self.product.name} / {self.label}"


class Order(models.Model):
    PENDING, CONFIRMED, PACKED, SHIPPED, DELIVERED, CANCELLED = (
        "pending", "confirmed", "packed", "shipped", "delivered", "cancelled",
    )
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (CONFIRMED, "Confirmed"),
        (PACKED, "Packed"),
        (SHIPPED, "Shipped"),
        (DELIVERED, "Delivered"),
        (CANCELLED, "Cancelled"),
    ]
    PROGRESS = [PENDING, CONFIRMED, PACKED, SHIPPED, DELIVERED]

    number = models.CharField(max_length=12, unique=True, editable=False)
    token = models.CharField(max_length=32, unique=True, editable=False)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    address = models.TextField()
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80, default="Tamil Nadu")
    pincode = models.CharField(max_length=6)
    notes = models.CharField(max_length=300, blank=True)
    subtotal = models.PositiveIntegerField(default=0)
    shipping = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=PENDING)
    courier_note = models.CharField(
        max_length=200, blank=True, help_text="Courier name or tracking number (optional)"
    )
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"{self.number} / {self.name}"

    def save(self, *args, **kwargs):
        if not self.number:
            while True:
                candidate = "FW" + "".join(secrets.choice("0123456789") for _ in range(6))
                if not Order.objects.filter(number=candidate).exists():
                    self.number = candidate
                    break
        if not self.token:
            self.token = secrets.token_hex(12)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("shop:order_success", args=[self.token])

    @property
    def progress_index(self):
        return self.PROGRESS.index(self.status) if self.status in self.PROGRESS else -1

    def restore_stock(self):
        """Put the items of a cancelled order back into stock."""
        with transaction.atomic():
            for item in self.items.select_related("product"):
                if item.product_id:
                    ProductSize.objects.filter(product_id=item.product_id, label=item.size).update(
                        stock=F("stock") + item.qty
                    )

    def set_status(self, new_status):
        old = self.status
        if new_status == old:
            return
        self.status = new_status
        self.save(update_fields=["status", "updated"])
        if new_status == self.CANCELLED and old != self.CANCELLED:
            self.restore_stock()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=160)
    size = models.CharField(max_length=20)
    price = models.PositiveIntegerField()
    qty = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.qty} x {self.name} ({self.size})"

    @property
    def line_total(self):
        return self.price * self.qty
