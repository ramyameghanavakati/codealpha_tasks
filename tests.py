from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Order, OrderItem, Product, ProductImage


class BoutiqueFlowTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Test silk saree",
            category="Sarees",
            description="A test piece for the boutique.",
            price="12500.00",
            image_url="https://example.com/saree.jpg",
            stock=4,
            is_featured=True,
        )

    def test_search_filters_products(self):
        response = self.client.get(reverse("home"), {"q": "silk"})
        self.assertContains(response, "Test silk saree")

        response = self.client.get(reverse("home"), {"q": "linen"})
        self.assertNotContains(response, "Test silk saree")

    def test_product_categories_are_restricted_to_canonical_values(self):
        categories = [
            "Sarees",
            "Kurtis",
            "Kurta Sets",
            "Anarkalis",
            "Lehengas",
            "Jewellery",
        ]
        self.assertEqual(
            [category for category, _ in Product.CATEGORY_CHOICES],
            categories,
        )

        invalid_product = Product(
            name="Invalid category test",
            category="sarees",
            description="A test piece with a non-canonical category.",
            price="100.00",
            image_url="https://example.com/piece.jpg",
        )
        with self.assertRaises(ValidationError):
            invalid_product.full_clean()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.create(
                    name=invalid_product.name,
                    category=invalid_product.category,
                    description=invalid_product.description,
                    price=invalid_product.price,
                    image_url=invalid_product.image_url,
                )

        response = self.client.get(reverse("home"), {"category": "sarees"})
        self.assertNotContains(response, self.product.name)

    def test_homepage_and_product_detail_render(self):
        response = self.client.get(reverse("home"))
        self.assertTemplateUsed(response, "boutique/index.html")
        self.assertContains(response, "Find your")
        self.assertContains(
            response,
            '/static/boutique/images/ramya-kanjivaram-product.jpeg',
        )
        self.assertContains(response, "THE WISHLIST")

        response = self.client.get(
            reverse("product_detail", args=[self.product.pk])
        )
        self.assertContains(response, self.product.name)
        self.assertContains(response, "ADD TO MY BAG")

    def test_saree_catalog_uses_uploaded_photos_and_excludes_placeholders(self):
        placeholder_names = [
            "Peacock Teal Silk Saree",
            "Peacock Tail Silk Saree",
            "Aaradhya Maroon Saree",
            "Aaradhya Maroon Silk Saree",
            "Emerald Kanchipuram Silk Saree",
            "Emerald & Mustard Kanchipuram Temple Border Silk Saree",
            "Kanchipuram Temple Border Silk Saree",
            "Royal Purple Banarasi Saree",
            "Royal Purple Banarasi Silk Saree",
        ]
        sarees = Product.objects.filter(category="Sarees").exclude(
            pk=self.product.pk
        )
        self.assertFalse(
            sarees.filter(name__in=placeholder_names).exists()
        )
        self.assertFalse(sarees.filter(image_url__iendswith=".svg").exists())
        self.assertFalse(
            ProductImage.objects.filter(
                product__category="Sarees",
                image_url__iendswith=".svg",
            ).exists()
        )

        product = Product.objects.get(
            name="Gulabi Banarasi Celebration Saree"
        )
        self.assertEqual(
            product.image_url,
            "/static/boutique/images/catalog/gulabi-banarasi-main.jpeg",
        )
        self.assertEqual(
            list(
                product.gallery_images.values_list("image_url", flat=True)
            ),
            [
                "/static/boutique/images/catalog/gulabi-banarasi-gallery-2.jpeg",
                "/static/boutique/images/catalog/gulabi-banarasi-gallery-3.jpeg",
                "/static/boutique/images/catalog/gulabi-banarasi-gallery-4.jpeg",
            ],
        )
        sarees_response = self.client.get(
            reverse("home"), {"category": "Sarees"}
        )
        all_pieces_response = self.client.get(reverse("home"))
        for response in (sarees_response, all_pieces_response):
            for name in placeholder_names:
                self.assertNotContains(response, name)
        self.assertNotContains(sarees_response, ".svg")

    def test_catalog_fixer_creates_a_product_card_per_saree_photo(self):
        from fix_catalog import (
            CATALOG_DIRECTORY,
            NON_SAREE_IMAGE_DETAILS,
            _saree_name_for_image,
            fix_saree_catalog,
        )

        image_paths = sorted(
            path
            for path in CATALOG_DIRECTORY.iterdir()
            if path.is_file()
            and path.suffix.casefold() in {".jpg", ".jpeg", ".png", ".webp"}
            and path.stem.casefold() not in NON_SAREE_IMAGE_DETAILS
        )
        image_urls = {
            f"/static/boutique/images/catalog/{path.name}"
            for path in image_paths
        }

        fix_saree_catalog()
        original_ids = dict(
            Product.objects.filter(
                category="Sarees",
                image_url__in=image_urls,
            ).values_list("image_url", "pk")
        )
        Product.objects.filter(pk__in=original_ids.values()).exclude(
            name="Gulabi Banarasi Celebration Saree"
        ).update(name="Outdated photo name", price=Decimal("1.00"))
        Product.objects.filter(
            name="Gulabi Banarasi Celebration Saree",
            image_url__in=image_urls,
        ).update(price=Decimal("1.00"))
        fix_saree_catalog()

        saree_products = Product.objects.filter(
            category="Sarees",
            image_url__in=image_urls,
        )
        self.assertEqual(saree_products.count(), len(image_urls))
        self.assertEqual(
            set(saree_products.values_list("image_url", flat=True)),
            image_urls,
        )
        self.assertEqual(
            dict(saree_products.values_list("image_url", "pk")),
            original_ids,
        )
        expected_products = {
            "gulabi-banarasi-main.jpeg": (
                "Gulabi Banarasi Celebration Saree",
                Decimal("16400.00"),
            ),
            "gulabi-banarasi-gallery-2.jpeg": (
                "Royal Wine Zari Saree",
                Decimal("14900.00"),
            ),
            "gulabi-banarasi-gallery-3.jpeg": (
                "Plum Heritage Silk Saree",
                Decimal("18500.00"),
            ),
            "gulabi-banarasi-gallery-4.jpeg": (
                "Soft Lavender Kanchipuram Saree",
                Decimal("15800.00"),
            ),
        }
        for product in saree_products:
            expected_name, expected_price = expected_products[
                product.image_url.rsplit("/", 1)[-1]
            ]
            self.assertEqual(product.name, expected_name)
            self.assertEqual(product.price, expected_price)
            self.assertNotIn(" - Photo ", product.name)
        self.assertEqual(
            len(set(saree_products.values_list("price", flat=True))),
            len(image_urls),
        )
        self.assertEqual(
            _saree_name_for_image(
                CATALOG_DIRECTORY / "sample-saree-Photo-5.jpg"
            ),
            "Sample Saree",
        )
        self.assertFalse(
            Product.objects.filter(
                category="Sarees",
                image_url__iendswith=".svg",
            ).exists()
        )
        self.assertFalse(
            ProductImage.objects.filter(
                product__category="Sarees",
                image_url__in=image_urls,
            ).exists()
        )
        for product in saree_products:
            self.assertGreater(product.price, 0)
            self.assertFalse(product.gallery_images.exists())

        response = self.client.get(
            reverse("home"), {"category": "Sarees"}
        )
        self.assertEqual(
            response.content.decode().count('<article class="product-card">'),
            Product.objects.filter(category="Sarees").count(),
        )
        for image_url in image_urls:
            self.assertContains(response, image_url)

    def test_catalog_fixer_updates_products_without_touching_other_categories(self):
        from fix_catalog import (
            CATALOG_DIRECTORY,
            NEW_CATALOG_IMAGE_DETAILS,
            UPDATED_CATEGORIES,
            fix_kurti_catalog,
        )

        image_paths = sorted(
            path
            for path in CATALOG_DIRECTORY.iterdir()
            if path.is_file()
            and path.suffix.casefold() in {".jpg", ".jpeg", ".png", ".webp"}
            and path.stem.casefold() in NEW_CATALOG_IMAGE_DETAILS
        )
        image_urls = {
            f"/static/boutique/images/catalog/{path.name}"
            for path in image_paths
        }
        self.assertEqual(len(image_paths), len(NEW_CATALOG_IMAGE_DETAILS))
        sarees_before = list(
            Product.objects.filter(category="Sarees").values_list(
                "pk", "name", "image_url", "price"
            )
        )
        kurtis_svg = Product.objects.create(
            name="Kurtis SVG remains untouched",
            category="Kurtis",
            description="A Kurtis row outside this catalog update.",
            price=Decimal("1000.00"),
            image_url="/static/boutique/images/catalog/kurtis-legacy.svg",
        )
        kurtis_before = list(
            Product.objects.filter(category="Kurtis").values_list(
                "pk", "name", "image_url", "price"
            )
        )

        fix_kurti_catalog()
        original_ids = dict(
            Product.objects.filter(image_url__in=image_urls).values_list(
                "image_url", "pk"
            )
        )
        Product.objects.filter(pk__in=original_ids.values()).update(
            name="Outdated style",
            category="Kurtis",
            price=Decimal("1.00"),
        )
        fix_kurti_catalog()

        products = Product.objects.filter(image_url__in=image_urls)
        self.assertEqual(products.count(), len(image_urls))
        self.assertEqual(
            dict(products.values_list("image_url", "pk")),
            original_ids,
        )
        expected_details = {
            f"/static/boutique/images/catalog/{path.name}":
                NEW_CATALOG_IMAGE_DETAILS[path.stem.casefold()]
            for path in image_paths
        }
        for product in products:
            name, category, price, _ = expected_details[product.image_url]
            self.assertEqual(product.name, name)
            self.assertEqual(product.category, category)
            self.assertEqual(product.price, price)
            self.assertNotRegex(product.name, r"\d+$")
            self.assertFalse(product.gallery_images.exists())
        self.assertEqual(
            len(set(products.values_list("price", flat=True))),
            len(image_urls),
        )
        self.assertFalse(
            Product.objects.filter(
                category__in=UPDATED_CATEGORIES,
                image_url__icontains=".svg",
            ).exists()
        )
        self.assertFalse(
            Product.objects.filter(
                category__in=UPDATED_CATEGORIES,
                image_url__icontains="/audit/",
            ).exists()
        )
        self.assertTrue(
            Product.objects.filter(
                pk=kurtis_svg.pk,
                image_url__iendswith=".svg",
            ).exists()
        )
        self.assertEqual(
            list(
                Product.objects.filter(category="Kurtis").values_list(
                    "pk", "name", "image_url", "price"
                )
            ),
            kurtis_before,
        )
        self.assertFalse(
            ProductImage.objects.filter(image_url__in=image_urls).exists()
        )
        self.assertEqual(
            list(
                Product.objects.filter(category="Sarees").values_list(
                    "pk", "name", "image_url", "price"
                )
            ),
            sarees_before,
        )
        for category in UPDATED_CATEGORIES:
            response = self.client.get(
                reverse("home"), {"category": category}
            )
            category_products = Product.objects.filter(category=category)
            self.assertEqual(
                response.content.decode().count(
                    '<article class="product-card">'
                ),
                category_products.count(),
            )
            for product in products.filter(category=category):
                self.assertContains(response, product.image_url)

    def test_lehenga_jewellery_fixer_creates_and_updates_separate_products(self):
        from fix_catalog import (
            CATALOG_DIRECTORY,
            LEHENGA_JEWELLERY_CATEGORIES,
            LEHENGA_JEWELLERY_IMAGE_DETAILS,
            fix_lehenga_jewellery_catalog,
        )

        image_paths = sorted(
            path
            for path in CATALOG_DIRECTORY.iterdir()
            if path.is_file()
            and path.suffix.casefold() in {".jpg", ".jpeg", ".png", ".webp"}
            and path.stem.casefold() in LEHENGA_JEWELLERY_IMAGE_DETAILS
        )
        image_urls = {
            f"/static/boutique/images/catalog/{path.name}"
            for path in image_paths
        }
        self.assertEqual(len(image_paths), 9)

        preserved_categories = (
            "Sarees",
            "Kurtis",
            "Kurta Sets",
            "Anarkalis",
        )
        preserved_before = list(
            Product.objects.filter(
                category__in=preserved_categories
            ).values_list("pk", "category", "name", "image_url", "price")
        )

        fix_lehenga_jewellery_catalog()
        original_ids = dict(
            Product.objects.filter(image_url__in=image_urls).values_list(
                "image_url", "pk"
            )
        )
        Product.objects.filter(pk__in=original_ids.values()).update(
            name="Outdated style",
            category="Jewellery",
            price=Decimal("1.00"),
        )
        fix_lehenga_jewellery_catalog()

        products = Product.objects.filter(image_url__in=image_urls)
        self.assertEqual(products.count(), 9)
        self.assertEqual(
            dict(products.values_list("image_url", "pk")),
            original_ids,
        )
        expected_details = {
            f"/static/boutique/images/catalog/{path.name}":
                LEHENGA_JEWELLERY_IMAGE_DETAILS[path.stem.casefold()]
            for path in image_paths
        }
        for product in products:
            name, category, price, _ = expected_details[product.image_url]
            self.assertEqual(product.name, name)
            self.assertEqual(product.category, category)
            self.assertEqual(product.price, price)
            self.assertNotRegex(product.name, r"\d+$")
            self.assertFalse(product.gallery_images.exists())

        self.assertEqual(
            len(set(products.values_list("price", flat=True))),
            len(image_urls),
        )
        self.assertFalse(
            Product.objects.filter(
                category__in=LEHENGA_JEWELLERY_CATEGORIES,
                image_url__icontains=".svg",
            ).exists()
        )
        self.assertFalse(
            Product.objects.filter(
                category__in=LEHENGA_JEWELLERY_CATEGORIES,
                image_url__icontains="/audit/",
            ).exists()
        )
        self.assertFalse(
            ProductImage.objects.filter(image_url__in=image_urls).exists()
        )
        self.assertEqual(
            list(
                Product.objects.filter(
                    category__in=preserved_categories
                ).values_list("pk", "category", "name", "image_url", "price")
            ),
            preserved_before,
        )

        for category in LEHENGA_JEWELLERY_CATEGORIES:
            response = self.client.get(
                reverse("home"), {"category": category}
            )
            category_products = products.filter(category=category)
            self.assertEqual(
                response.content.decode().count(
                    '<article class="product-card">'
                ),
                category_products.count(),
            )
            for product in category_products:
                self.assertContains(response, product.image_url)

    def test_seeded_products_and_galleries_use_category_matched_images(self):
        expected_products = {
            "Gulabi Banarasi Celebration Saree": (
                "Sarees",
                "catalog/gulabi-banarasi-main.jpeg",
            ),
            "Meenakshi Embroidered Anarkali": (
                "Anarkalis",
                "catalog/anarkali.svg",
            ),
            "Noor Hand-Embroidered Lehenga": ("Lehengas", "catalog/lehenga.svg"),
            "Malli Floral Embroidered Kurti": ("Kurtis", "audit/lehenga.jpg"),
            "Saanvi Festive Kurta Set": ("Kurta Sets", "audit/lehenga.jpg"),
            "Temple Gold-Finish Jhumka Earrings": (
                "Jewellery",
                "catalog/temple-jhumka.svg",
            ),
        }
        seeded_products = Product.objects.exclude(pk=self.product.pk)

        for product in seeded_products:
            self.assertIn(product.name, expected_products)
            expected_category, expected_image = expected_products[product.name]
            self.assertEqual(product.category, expected_category)
            self.assertEqual(
                urlsplit(product.image_url).path,
                f"/static/boutique/images/{expected_image}",
            )
            local_image = (
                Path(__file__).resolve().parent
                / "static"
                / "boutique"
                / "images"
                / expected_image
            )
            self.assertTrue(local_image.is_file(), f"Missing {local_image}")
            for gallery_image in product.gallery_images.all():
                self.assertTrue(gallery_image.image_url)
                if gallery_image.image_url.startswith("/static/"):
                    image_path = urlsplit(gallery_image.image_url).path
                    relative_image = image_path.replace(
                        "/static/boutique/images/", ""
                    )
                    self.assertTrue(
                        (
                            Path(__file__).resolve().parent
                            / "static"
                            / "boutique"
                            / "images"
                            / relative_image
                        ).is_file()
                    )

    def test_uploaded_gulabi_saree_photos_keep_the_existing_price(self):
        product = Product.objects.get(
            name="Gulabi Banarasi Celebration Saree"
        )
        self.assertEqual(product.price, Decimal("16400.00"))
        self.assertIsNone(product.compare_at_price)
        self.assertEqual(
            product.image_url,
            "/static/boutique/images/catalog/gulabi-banarasi-main.jpeg",
        )
        self.assertEqual(
            list(
                product.gallery_images.values_list("image_url", flat=True)
            ),
            [
                "/static/boutique/images/catalog/gulabi-banarasi-gallery-2.jpeg",
                "/static/boutique/images/catalog/gulabi-banarasi-gallery-3.jpeg",
                "/static/boutique/images/catalog/gulabi-banarasi-gallery-4.jpeg",
            ],
        )
        response = self.client.get(
            reverse("product_detail", args=[product.pk])
        )
        self.assertContains(response, product.image_url)
        for photo in product.gallery_images.all():
            self.assertContains(response, photo.image_url)

    def test_product_gallery_renders_ten_or_more_images(self):
        product = Product.objects.get(
            name="Gulabi Banarasi Celebration Saree"
        )
        ProductImage.objects.bulk_create(
            [
                ProductImage(
                    product=product,
                    image_url=f"{product.image_url}?view={index}",
                    alt_text=f"Gallery view {index}",
                    sort_order=index,
                )
                for index in range(10)
            ]
        )

        home_response = self.client.get(reverse("home"))
        detail_response = self.client.get(
            reverse("product_detail", args=[product.pk])
        )

        self.assertGreaterEqual(
            home_response.content.count(b"data-card-thumb"), 11
        )
        self.assertGreaterEqual(
            detail_response.content.count(b'class="gallery-thumbnail'), 11
        )

    def test_discount_percent_is_zero_without_a_valid_compare_price(self):
        self.product.compare_at_price = Decimal("100.00")
        self.product.price = Decimal("75.00")
        self.assertEqual(self.product.discount_percent, 25)

        self.product.compare_at_price = Decimal("70.00")
        self.assertEqual(self.product.discount_percent, 0)

    def test_order_history_requires_login_and_shows_only_customer_orders(self):
        customer = User.objects.create_user(
            username="asha",
            password="D!waliSilk2026",
        )
        order = Order.objects.create(
            user=customer,
            full_name="Asha Rao",
            email="asha@example.com",
            phone="9876543210",
            address="12 Flower Market Road",
            city="Jaipur",
            postal_code="302001",
            shipping_address="12 Flower Market Road, Jaipur, 302001",
            total_amount="12500.00",
            payment_method="cod",
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            quantity=1,
            unit_price=self.product.price,
        )
        another_customer = User.objects.create_user(
            username="meera",
            password="Silk!Saree2026",
        )
        another_order = Order.objects.create(
            user=another_customer,
            full_name="Meera Iyer",
            email="meera@example.com",
            phone="9876543211",
            address="4 Temple Street",
            city="Chennai",
            postal_code="600001",
            payment_method="cod",
        )

        response = self.client.get(reverse("my_orders"))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('my_orders')}",
        )
        response = self.client.get(reverse("order_detail", args=[order.pk]))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('order_detail', args=[order.pk])}",
        )

        self.client.force_login(customer)
        response = self.client.get(reverse("my_orders"))
        self.assertContains(response, f"ORDER #{order.pk}")
        self.assertNotContains(response, f"ORDER #{another_order.pk}")

        response = self.client.get(
            reverse("order_detail", args=[order.pk])
        )
        self.assertContains(response, order.shipping_address)
        self.assertContains(response, self.product.name)
        self.assertContains(response, "₹12500.00")
        self.assertContains(response, "Pending")

        response = self.client.get(
            reverse("order_detail", args=[another_order.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_customer_can_sign_up_and_sign_in(self):
        response = self.client.post(
            reverse("signup"),
            {
                "first_name": "Asha",
                "last_name": "Rao",
                "username": "asha.rao",
                "email": "asha@example.com",
                "password1": "Diwali!SilkDrape2026",
                "password2": "Diwali!SilkDrape2026",
            },
        )
        self.assertRedirects(response, reverse("home"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

        self.client.logout()
        response = self.client.post(
            reverse("login"),
            {
                "username": "asha.rao",
                "password": "Diwali!SilkDrape2026",
            },
        )
        self.assertRedirects(response, reverse("home"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_add_to_cart_and_update_quantity(self):
        response = self.client.post(
            reverse("add_to_cart", args=[self.product.pk]), {"quantity": 2}
        )
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(self.client.session["cart"], {str(self.product.pk): 2})

        response = self.client.post(
            reverse("update_cart", args=[self.product.pk]), {"quantity": 3}
        )
        self.assertRedirects(response, reverse("cart"))
        self.assertEqual(self.client.session["cart"], {str(self.product.pk): 3})

    def test_checkout_creates_order_snapshots_and_decrements_stock(self):
        session = self.client.session
        session["cart"] = {str(self.product.pk): 2}
        session.save()

        response = self.client.post(
            reverse("checkout"),
            {
                "full_name": "Asha Rao",
                "email": "asha@example.com",
                "phone": "9876543210",
                "address": "12 Flower Market Road",
                "city": "Jaipur",
                "postal_code": "302001",
                "payment_method": "cod",
            },
        )

        order = Order.objects.get()
        item = OrderItem.objects.get(order=order)
        self.assertRedirects(
            response, reverse("order_success", args=[order.pk])
        )
        self.assertEqual(order.total, Decimal("25000.00"))
        self.assertEqual(order.total_amount, Decimal("25000.00"))
        self.assertEqual(
            order.shipping_address,
            "12 Flower Market Road, Jaipur, 302001",
        )
        self.assertEqual(order.status, Order.STATUS_PENDING)
        self.assertEqual(item.product_name, self.product.name)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.assertEqual(self.client.session["cart"], {})

    def test_checkout_rejects_quantity_above_current_stock(self):
        session = self.client.session
        session["cart"] = {str(self.product.pk): 5}
        session.save()

        response = self.client.post(
            reverse("checkout"),
            {
                "full_name": "Asha Rao",
                "email": "asha@example.com",
                "phone": "9876543210",
                "address": "12 Flower Market Road",
                "city": "Jaipur",
                "postal_code": "302001",
                "payment_method": "cod",
            },
        )

        self.assertRedirects(response, reverse("cart"))
        self.assertFalse(Order.objects.exists())
