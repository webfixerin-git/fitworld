from django.conf import settings

from .cart import Cart
from .models import Category


def site(request):
    return {
        "SHOP": settings.SHOP,
        "nav_categories": Category.objects.all()[:5],
        "cart_count": len(Cart(request)) if hasattr(request, "session") else 0,
    }
