# The Wishlist

A Django and SQLite boutique shop for Indian occasion wear. It includes a responsive storefront, searchable product catalogue, session-based shopping bag, customer accounts, and a cash-on-delivery checkout.

## Run it locally

From the `Ecommerce` folder, run these commands in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The migrations add sample sarees, kurtis, lehengas and jewellery to the SQLite catalogue. Create a staff account with `python manage.py createsuperuser` to manage products and update order statuses at <http://127.0.0.1:8000/admin/>.

To reapply the category-corrected catalog migration to an existing database, run `python fix_catalog.py`. The script delegates to Django migrations and does not rely on fields outside the current `Product` model.

In development, Django and `django-browser-reload` provide faster updates: keep `runserver` running and the browser refreshes automatically when Python, templates, CSS, or JavaScript files change. This reload behavior is disabled when `DJANGO_DEBUG=0`.

## A beginner's map of the files

- `manage.py` is Django's command-line entry point; use it for migrations, the development server and the admin account.
- `ramya_boutique/settings.py` configures Django, the SQLite database, templates, static files and authentication.
- `ramya_boutique/urls.py` sends the admin and shop URLs to their respective apps.
- `ramya_boutique/asgi.py` and `ramya_boutique/wsgi.py` are the standard entry points used by ASGI and WSGI web servers.
- `boutique/apps.py` registers the shop app with Django.
- `boutique/models.py` describes catalogue products, ordered gallery images, customer orders, delivery addresses, saved totals and item/price snapshots.
- `boutique/migrations/` creates the database tables, seeds example products, corrects category imagery, and safely backfills order-history fields.
- `boutique/forms.py` validates sign-up and delivery information before Django accepts it.
- `boutique/views.py` handles search, product detail, cart updates, accounts, stock checks, checkout, and customer-only order history/detail.
- `boutique/urls.py` gives each storefront action a readable URL.
- `boutique/admin.py` makes products and orders manageable in Django's built-in admin.
- `boutique/context_processors.py` makes the current shopping-bag count available in every page header.
- `templates/boutique/base.html` is the shared header, search, navigation and footer.
- `templates/boutique/index.html` is the homepage and product collection.
- `templates/boutique/product_detail.html` shows an individual product gallery and quantity controls.
- `templates/boutique/orders.html` lists the signed-in customer's orders.
- `templates/boutique/order_detail.html` shows one signed-in customer's itemized order and delivery information.
- `templates/boutique/` also contains the cart, checkout, login, signup and confirmation pages.
- `boutique/static/boutique/style.css` provides the responsive ivory, maroon and antique-gold boutique design.
- `boutique/static/boutique/store.js` adds small browser-side touches; product search, cart, account and checkout are handled by Django.
- `boutique/static/boutique/images/` contains the supplied local product photos and category-specific SVG previews for products awaiting photography.
- `boutique/tests.py` covers searching, bag updates and order/stock behaviour.
- `requirements.txt` lists Django; `.gitignore` keeps local databases, secrets and virtual environments out of source control.
- The homepage is a Django template named `index.html`; its styles and JavaScript are kept in the app's static folder.

Google Fonts are loaded online. Product records can have as many ordered `ProductImage` gallery entries as needed; missing gallery photos fall back to the product's main image. Checkout currently records cash-on-delivery orders only; it does not collect card details or process online payments. Before public deployment, set a private `DJANGO_SECRET_KEY`, turn `DJANGO_DEBUG` off, and configure `DJANGO_ALLOWED_HOSTS`.
