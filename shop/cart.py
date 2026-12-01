from .models import Product, ProductSize


class Cart:
    """Session based cart. Keys look like '<product_id>:<size>'."""

    def __init__(self, request):
        self.session = request.session
        self.data = self.session.setdefault("cart", {})

    def _save(self):
        self.session.modified = True

    @staticmethod
    def key(product_id, size):
        return f"{product_id}:{size}"

    def add(self, product_id, size, qty):
        k = self.key(product_id, size)
        self.data[k] = self.data.get(k, 0) + qty
        self._save()

    def set(self, key, qty):
        if key in self.data:
            if qty <= 0:
                del self.data[key]
            else:
                self.data[key] = qty
            self._save()

    def remove(self, key):
        if self.data.pop(key, None) is not None:
            self._save()

    def clear(self):
        self.session["cart"] = {}
        self.session.modified = True
        self.data = self.session["cart"]

    def __len__(self):
        return sum(self.data.values())

    def lines(self):
        """Return cart lines with live price and stock. Drops products that no longer exist."""
        ids = {int(k.split(":", 1)[0]) for k in self.data}
        products = {p.id: p for p in Product.objects.active().with_related().filter(id__in=ids)}
        stocks = {(s.product_id, s.label): s.stock for s in ProductSize.objects.filter(product_id__in=ids)}
        lines = []
        for k, qty in list(self.data.items()):
            pid, size = k.split(":", 1)
            product = products.get(int(pid))
            if product is None or (product.id, size) not in stocks:
                del self.data[k]
                self._save()
                continue
            stock = stocks[(product.id, size)]
            lines.append(
                {
                    "key": k,
                    "product": product,
                    "size": size,
                    "qty": qty,
                    "stock": stock,
                    "ok": 0 < qty <= stock,
                    "line_total": product.price * qty,
                }
            )
        return lines

    def subtotal(self, lines=None):
        lines = self.lines() if lines is None else lines
        return sum(l["line_total"] for l in lines)
