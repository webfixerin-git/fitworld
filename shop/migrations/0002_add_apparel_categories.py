from django.db import migrations


APPAREL_CATEGORIES = [
    ("Hoodie", "hoodie", 5),
    ("Shirts", "shirts", 6),
    ("Pants", "pants", 7),
]


def add_apparel_categories(apps, schema_editor):
    Category = apps.get_model("shop", "Category")
    db_alias = schema_editor.connection.alias
    for name, slug, order in APPAREL_CATEGORIES:
        Category.objects.using(db_alias).get_or_create(
            slug=slug,
            defaults={"name": name, "order": order},
        )


def remove_apparel_categories(apps, schema_editor):
    Category = apps.get_model("shop", "Category")
    db_alias = schema_editor.connection.alias
    for _, slug, _ in APPAREL_CATEGORIES:
        Category.objects.using(db_alias).filter(slug=slug, products__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("shop", "0001_initial")]

    operations = [
        migrations.RunPython(add_apparel_categories, remove_apparel_categories),
    ]
