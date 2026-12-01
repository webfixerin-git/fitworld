from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import CheckoutForm, TrackForm
from .models import SIZE_ORDER, Category, Order, OrderItem, Product, ProductSize


def wa_link(text):
    return f"https://wa.me/{settings.SHOP['whatsapp']}?text={quote(text)}"


def home(request):
    products = Product.objects.active().with_related()
    featured = [p for p in products.filter(is_featured=True)[:3] if p.main_image]
    arrivals = products[:8]
    categories = Category.objects.annotate(
        n=Count("products", filter=Q(products__is_active=True))
    ).filter(n__gt=0).order_by("order", "name")
    return render(request, "shop/home.html", {"featured": featured, "arrivals": arrivals, "categories": categories})


def product_list(request, slug=None):
    category = get_object_or_404(Category, slug=slug) if slug else None
    qs = Product.objects.active().with_related()
    if category:
        qs = qs.filter(category=category)

    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(category__name__icontains=q))

    size = request.GET.get("size", "")
    if size in SIZE_ORDER:
        qs = qs.filter(sizes__label=size, sizes__stock__gt=0).distinct()

    def to_int(v):
        return int(v) if v and v.isdigit() else None

    pmin, pmax = to_int(request.GET.get("min")), to_int(request.GET.get("max"))
    if pmin is not None:
        qs = qs.filter(price__gte=pmin)
    if pmax is not None:
        qs = qs.filter(price__lte=pmax)

    sort = request.GET.get("sort", "new")
    qs = qs.order_by({"price_asc": "price", "price_desc": "-price"}.get(sort, "-created"))

    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    categories = Category.objects.all()
    if category and category.slug == "caps":
        size_options = []
    elif category and category.slug == "pants":
        size_options = ["28", "30", "32", "34", "36", "38", "40", "42"]
    else:
        size_options = [s for s in SIZE_ORDER if s not in {"One size", "Free size"}]
    return render(
        request,
        "shop/product_list.html",
        {
            "category": category,
            "page": page,
            "categories": categories,
            "size_options": size_options,
            "f": {"q": q, "size": size, "min": pmin or "", "max": pmax or "", "sort": sort},
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.active().with_related(), slug=slug)
    related = (
        Product.objects.active().with_related().filter(category=product.category).exclude(pk=product.pk)[:4]
    )
    wa_text = f"Hi Fit World, I want to order: {product.name} (Rs {product.price}). {request.build_absolute_uri()}"
    return render(
        request,
        "shop/product_detail.html",
        {"product": product, "related": related, "wa_url": wa_link(wa_text)},
    )


# ---------------- Cart ----------------

@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product.objects.active(), pk=product_id)
    size = request.POST.get("size", "")
    try:
        qty = max(1, min(int(request.POST.get("qty", 1)), 10))
    except ValueError:
        qty = 1
    variant = ProductSize.objects.filter(product=product, label=size).first()
    if variant is None:
        messages.error(request, "Choose a size first.")
        return redirect(product)
    cart = Cart(request)
    already = cart.data.get(Cart.key(product.id, size), 0)
    if variant.stock <= 0:
        messages.error(request, f"Size {size} is sold out.")
        return redirect(product)
    qty = min(qty, max(variant.stock - already, 0))
    if qty == 0:
        messages.error(request, f"You already have all {variant.stock} pieces of size {size} in your bag.")
        return redirect("shop:cart")
    cart.add(product.id, size, qty)
    messages.success(request, f"Added to bag: {product.name}, size {size}.")
    return redirect("shop:cart")


def cart_view(request):
    cart = Cart(request)
    lines = cart.lines()
    subtotal = cart.subtotal(lines)
    shipping = settings.SHIPPING_FEE if lines else 0
    return render(
        request,
        "shop/cart.html",
        {
            "lines": lines,
            "subtotal": subtotal,
            "shipping": shipping,
            "total": subtotal + shipping,
            "all_ok": all(l["ok"] for l in lines),
        },
    )


@require_POST
def cart_update(request):
    key = request.POST.get("key", "")
    try:
        qty = int(request.POST.get("qty", 1))
    except ValueError:
        qty = 1
    Cart(request).set(key, min(qty, 10))
    return redirect("shop:cart")


@require_POST
def cart_remove(request):
    Cart(request).remove(request.POST.get("key", ""))
    return redirect("shop:cart")


# ---------------- Checkout & orders ----------------

def checkout(request):
    cart = Cart(request)
    lines = cart.lines()
    if not lines:
        messages.info(request, "Your bag is empty.")
        return redirect("shop:list")
    if not all(l["ok"] for l in lines):
        messages.error(request, "Some items are out of stock. Update your bag to continue.")
        return redirect("shop:cart")

    subtotal = cart.subtotal(lines)
    shipping = settings.SHIPPING_FEE
    form = CheckoutForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            # Re-check stock inside the transaction so two buyers cannot take the last piece.
            sizes = {
                (s.product_id, s.label): s
                for s in ProductSize.objects.select_for_update().filter(
                    product_id__in=[l["product"].id for l in lines]
                )
            }
            for l in lines:
                if sizes[(l["product"].id, l["size"])].stock < l["qty"]:
                    messages.error(request, f"{l['product'].name} ({l['size']}) just sold out.")
                    return redirect("shop:cart")
            order = form.save(commit=False)
            order.subtotal, order.shipping, order.total = subtotal, shipping, subtotal + shipping
            order.save()
            for l in lines:
                OrderItem.objects.create(
                    order=order, product=l["product"], name=l["product"].name,
                    size=l["size"], price=l["product"].price, qty=l["qty"],
                )
                ProductSize.objects.filter(product=l["product"], label=l["size"]).update(stock=F("stock") - l["qty"])
        cart.clear()
        return redirect(order)

    return render(
        request, "shop/checkout.html",
        {"form": form, "lines": lines, "subtotal": subtotal, "shipping": shipping, "total": subtotal + shipping},
    )


def order_success(request, token):
    order = get_object_or_404(Order.objects.prefetch_related("items"), token=token)
    text = (
        f"Hi Fit World, I placed order {order.number} on the website. "
        f"Name: {order.name}. Please confirm my order."
    )
    return render(request, "shop/order_success.html", {"order": order, "wa_url": wa_link(text)})


def track_order(request):
    form = TrackForm(request.POST or None)
    order = None
    if request.method == "POST" and form.is_valid():
        order = (
            Order.objects.prefetch_related("items")
            .filter(number=form.cleaned_data["number"], phone__endswith=form.cleaned_data["phone"])
            .first()
        )
        if order is None:
            form.add_error(None, "No order found. Check the order number and the mobile number you used.")
    return render(request, "shop/track.html", {"form": form, "order": order})
