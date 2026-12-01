from django.db import migrations, models


SIZE_CHOICES = [
    (size, size)
    for size in [
        "28", "30", "32", "34", "36", "38", "40", "42",
        "XS", "S", "M", "L", "XL", "XXL", "3XL", "One size", "Free size",
    ]
]


def make_caps_one_size(apps, schema_editor):
    ProductSize = apps.get_model("shop", "ProductSize")
    db = schema_editor.connection.alias
    caps_sizes = ProductSize.objects.using(db).filter(product__category__slug="caps").order_by("pk")
    for size in caps_sizes:
        if size.label == "One size":
            continue
        one_size, created = ProductSize.objects.using(db).get_or_create(
            product_id=size.product_id,
            label="One size",
            defaults={"stock": size.stock},
        )
        if not created:
            ProductSize.objects.using(db).filter(pk=one_size.pk).update(stock=one_size.stock + size.stock)
        size.delete()


class Migration(migrations.Migration):
    dependencies = [("shop", "0002_add_apparel_categories")]

    operations = [
        migrations.AlterField(
            model_name="productsize",
            name="label",
            field=models.CharField(choices=SIZE_CHOICES, max_length=20),
        ),
        migrations.RunPython(make_caps_one_size, migrations.RunPython.noop),
    ]
