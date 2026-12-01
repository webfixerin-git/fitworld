# Fit World Clothing: online store (Phase 1)

Django e-commerce site for Fit World Clothing, Salem. Customers browse, add to bag and place orders with
**Cash on Delivery**. The owner confirms orders on WhatsApp and manages everything from an owner dashboard.

## Run it locally (Windows / Mac / Linux)

```bash
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # sample products with placeholder photos (optional)
python manage.py createsuperuser
python manage.py runserver
```

* Shop: http://127.0.0.1:8000/
* Owner dashboard: http://127.0.0.1:8000/manage/  (log in with the superuser)
* Product admin: http://127.0.0.1:8000/admin/

## What is included

| Area | Pages |
|---|---|
| Customer | Home, shop with filters (category, size, price, sort, search), product page with gallery, bag, checkout (COD), order confirmation, order tracking |
| Orders | Pending, Confirmed, Packed, Shipped, Delivered, Cancelled. Cancelling returns items to stock |
| WhatsApp | "Order on WhatsApp" on every product, "Confirm on WhatsApp" after checkout, message-customer button for the owner |
| Owner | Dashboard (today's orders, pending, 7 day sales, low stock), order list with search, order detail with status and courier note |
| Products | Add/edit in `/admin/`: photos, price, old price (shows % off), sizes with stock, featured flag, hide/show |

## Add real products

1. Open `/admin/` > Products > Add product.
2. Choose the product type (Hoodie, Shirts, or Pants), upload 2 to 4 photos (portrait 4:5 looks best), set price, and add sizes with stock.
3. Tick **Is featured** on up to 3 products to show them in the home page hero.
4. Remove the demo products: delete them in the admin, or run `python manage.py seed_demo --reset` only on a test copy.

The category migration adds Hoodie, Shirts, and Pants as separate choices for products. Existing categories and products are kept as they are. In the admin, use the Category filter to view and manage one type at a time.

## Settings you will want to change

Copy `.env.example` to `.env`:

* `SHOP_PHONE`, `SHOP_WHATSAPP` (country code first, e.g. 917356095099), `SHOP_INSTAGRAM`
* `SHIPPING_FEE` (rupees, 0 means free delivery)
* Shop address and Google rating are in `fitworld/settings.py` under `SHOP`.

## Deploy (short version)

1. Set `DEBUG=0`, a long random `SECRET_KEY`, `ALLOWED_HOSTS=yourdomain.com`, `CSRF_TRUSTED_ORIGINS=https://yourdomain.com`, and `HTTPS=1`.
2. `python manage.py collectstatic --noinput`, run with `gunicorn fitworld.wsgi`.
3. Static files are served by WhiteNoise. **Serve `/media/` (product photos) from nginx** pointing at the `media/` folder.
4. Back up `db.sqlite3` and `media/` regularly. For heavier traffic, switch to PostgreSQL.

## Phase 2 ideas

Razorpay online payment, coupon codes, customer accounts, reviews, Instagram feed sync, order emails/WhatsApp API messages.
