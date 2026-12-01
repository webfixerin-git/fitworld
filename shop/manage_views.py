from datetime import timedelta
from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Order, ProductSize

staff_required = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="/manage/login/")


@staff_required
def dashboard(request):
    today = timezone.localdate()
    live = Order.objects.exclude(status=Order.CANCELLED)

    days = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        day_qs = live.filter(created__date=d)
        days.append({"date": d, "count": day_qs.count(), "sales": day_qs.aggregate(s=Sum("total"))["s"] or 0})
    peak = max([d["sales"] for d in days] + [1])
    for d in days:
        d["pct"] = round(d["sales"] * 100 / peak)

    ctx = {
        "today_orders": Order.objects.filter(created__date=today).count(),
        "pending": Order.objects.filter(status=Order.PENDING).count(),
        "to_ship": Order.objects.filter(status__in=[Order.CONFIRMED, Order.PACKED]).count(),
        "week_sales": sum(d["sales"] for d in days),
        "days": days,
        "recent": Order.objects.prefetch_related("items")[:8],
        "low_stock": ProductSize.objects.select_related("product")
        .filter(product__is_active=True, stock__lte=settings.LOW_STOCK_LIMIT)
        .order_by("stock", "product__name")[:10],
    }
    return render(request, "manage/dashboard.html", ctx)


@staff_required
def order_list(request):
    status = request.GET.get("status", "")
    q = request.GET.get("q", "").strip()
    qs = Order.objects.prefetch_related("items")
    if status in dict(Order.STATUS_CHOICES):
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(name__icontains=q) | Q(phone__icontains=q))
    counts = dict(Order.objects.values_list("status").annotate(n=Count("id")))
    tabs = [("", "All", sum(counts.values()))] + [(k, v, counts.get(k, 0)) for k, v in Order.STATUS_CHOICES]
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "manage/orders.html", {"page": page, "tabs": tabs, "status": status, "q": q})


@staff_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)
    if request.method == "POST":
        new = request.POST.get("status")
        if order.status == Order.CANCELLED:
            messages.error(request, "A cancelled order cannot be changed.")
        elif new in dict(Order.STATUS_CHOICES):
            order.courier_note = request.POST.get("courier_note", "").strip()[:200]
            order.save(update_fields=["courier_note", "updated"])
            order.set_status(new)
            messages.success(request, f"Order {order.number} is now {order.get_status_display().lower()}.")
        return redirect("manage:order", pk=order.pk)

    text = f"Hi {order.name}, this is Fit World Clothing about your order {order.number}."
    return render(
        request,
        "manage/order_detail.html",
        {
            "order": order,
            "statuses": Order.STATUS_CHOICES,
            "wa_customer": f"https://wa.me/91{order.phone}?text={quote(text)}",
        },
    )
