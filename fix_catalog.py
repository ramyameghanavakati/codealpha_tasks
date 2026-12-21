import os
import re
from decimal import Decimal
from pathlib import Path

import django
from django.core.management import call_command


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ramya_boutique.settings")
django.setup()

from django.db import transaction
from django.db.models import Q

from boutique.models import Product, ProductImage


PLACEHOLDER_SAREE_NAMES = (
    "Peacock Teal Silk Saree",
    "Peacock Tail Silk Saree",
    "Aaradhya Maroon Saree",
    "Aaradhya Maroon Silk Saree",
    "Emerald Kanchipuram Silk Saree",
    "Emerald & Mustard Kanchipuram Temple Border Silk Saree",
    "Kanchipuram Temple Border Silk Saree",
    "Royal Purple Banarasi Saree",
    "Royal Purple Banarasi Silk Saree",
)

GULABI_SAREE_NAME = "Gulabi Banarasi Celebration Saree"
CATALOG_DIRECTORY = (
    Path(__file__).resolve().parent
    / "boutique"
    / "static"
    / "boutique"
    / "images"
    / "catalog"
)
SAREE_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
SAREE_IMAGE_DETAILS = {
    "gulabi-banarasi-main": (
        GULABI_SAREE_NAME,
        Decimal("16400.00"),
    ),
    "gulabi-banarasi-gallery-2": (
        "Royal Wine Zari Saree",
        Decimal("14900.00"),
    ),
    "gulabi-banarasi-gallery-3": (
        "Plum Heritage Silk Saree",
        Decimal("18500.00"),
    ),
    "gulabi-banarasi-gallery-4": (
        "Soft Lavender Kanchipuram Saree",
        Decimal("15800.00"),
    ),
}
KURTI_CATEGORIES = ("Kurtis", "Kurta Sets", "Anarkalis")
KURTI_IMAGE_DETAILS = {
    "mauve-moonlight-embroidered-kurti": (
        "Mauve Moonlight Embroidered Kurti",
        "Kurtis",
        Decimal("3490.00"),
        "A soft mauve kurti with ornate embroidery and a graceful matching drape.",
    ),
    "rose-parrot-garden-anarkali": (
        "Rose Parrot Garden Anarkali",
        "Anarkalis",
        Decimal("2890.00"),
        "A rose-pink Anarkali with playful bird motifs and a vibrant woven dupatta.",
    ),
    "sage-meadow-striped-kurti": (
        "Sage Meadow Striped Kurti",
        "Kurtis",
        Decimal("2450.00"),
        "A sage kurti set with delicate stripes, warm accents and a flowing dupatta.",
    ),
    "emerald-heirloom-zari-kurti": (
        "Emerald Heirloom Zari Kurti",
        "Kurtis",
        Decimal("3200.00"),
        "A deep emerald kurti set finished with elegant, heirloom-inspired zari.",
    ),
    "teal-gulmohar-kurta-set": (
        "Teal Gulmohar Kurta Set",
        "Kurta Sets",
        Decimal("2490.00"),
        "A teal kurta set with delicate gold motifs and a softly printed dupatta.",
    ),
    "chocolate-bow-kurta-set": (
        "Chocolate Bow Embroidered Set",
        "Kurta Sets",
        Decimal("2850.00"),
        "A rich chocolate kurta set with understated bow embroidery.",
    ),
    "maroon-rose-garden-kurta-set": (
        "Maroon Rose Garden Kurta Set",
        "Kurta Sets",
        Decimal("3190.00"),
        "A deep maroon kurta set paired with a floral ivory dupatta.",
    ),
    "mauve-zari-grace-kurta-set": (
        "Mauve Zari Grace Kurta Set",
        "Kurta Sets",
        Decimal("3550.00"),
        "A graceful mauve kurta set finished with delicate embroidered borders.",
    ),
    "rosewood-evening-anarkali": (
        "Rosewood Evening Anarkali",
        "Anarkalis",
        Decimal("3690.00"),
        "A flowing rose-toned Anarkali with subtle embellishment and a matching dupatta.",
    ),
    "mauve-seaside-anarkali": (
        "Mauve Seaside Anarkali",
        "Anarkalis",
        Decimal("4150.00"),
        "A soft mauve Anarkali with refined neckline detail and a sheer dupatta.",
    ),
    "champagne-noor-anarkali": (
        "Champagne Noor Anarkali",
        "Anarkalis",
        Decimal("4590.00"),
        "A champagne-toned Anarkali suit with fine embroidery and a scalloped dupatta.",
    ),
    "plum-heritage-anarkali": (
        "Plum Heritage Anarkali",
        "Anarkalis",
        Decimal("4990.00"),
        "A plum Anarkali suit with ornate gold embroidery and a festive flowing silhouette.",
    ),
}
NEW_CATALOG_IMAGE_DETAILS = {
    stem: details
    for stem, details in KURTI_IMAGE_DETAILS.items()
    if details[1] in {"Kurta Sets", "Anarkalis"}
    and stem != "rose-parrot-garden-anarkali"
}
UPDATED_CATEGORIES = ("Kurta Sets", "Anarkalis")
LEHENGA_JEWELLERY_IMAGE_DETAILS = {
    "crimson-zari-royale-lehenga": (
        "Crimson Zari Royale Lehenga",
        "Lehengas",
        Decimal("8900.00"),
        "A crimson bridal lehenga with intricate gold zari and a flowing dupatta.",
    ),
    "olive-temple-heritage-lehenga": (
        "Olive Temple Heritage Lehenga",
        "Lehengas",
        Decimal("11400.00"),
        "An olive-green lehenga with a traditional temple-inspired border.",
    ),
    "violet-banarasi-grace-lehenga": (
        "Violet Banarasi Grace Lehenga",
        "Lehengas",
        Decimal("13800.00"),
        "A violet Banarasi lehenga with a contrasting purple and gold drape.",
    ),
    "maroon-champagne-bridal-lehenga": (
        "Maroon Champagne Bridal Lehenga",
        "Lehengas",
        Decimal("16900.00"),
        "A maroon and champagne bridal lehenga with ornate gold embroidery.",
    ),
    "temple-lakshmi-pearl-necklace": (
        "Temple Lakshmi Pearl Necklace Set",
        "Jewellery",
        Decimal("1450.00"),
        "A temple-style gold-finish necklace with pearl drops and matching earrings.",
    ),
    "antique-gold-coin-haar": (
        "Antique Gold Coin Haar Set",
        "Jewellery",
        Decimal("2290.00"),
        "A layered antique-gold necklace set with traditional coin detailing.",
    ),
    "silver-moonlight-necklace-set": (
        "Silver Moonlight Necklace Set",
        "Jewellery",
        Decimal("3150.00"),
        "A silver-tone necklace set with sparkling stones and coordinated earrings.",
    ),
    "emerald-teardrop-bridal-set": (
        "Emerald Teardrop Bridal Set",
        "Jewellery",
        Decimal("4490.00"),
        "A gold-finish bridal necklace set accented with emerald-green teardrops.",
    ),
    "pearl-bow-elegance-necklace": (
        "Pearl Bow Elegance Necklace",
        "Jewellery",
        Decimal("5800.00"),
        "A delicate pearl necklace set with bow-shaped accents and matching earrings.",
    ),
}
NON_SAREE_IMAGE_DETAILS = {
    **KURTI_IMAGE_DETAILS,
    **LEHENGA_JEWELLERY_IMAGE_DETAILS,
}
LEHENGA_JEWELLERY_CATEGORIES = ("Lehengas", "Jewellery")


def _saree_name_for_image(image_path):
    details = SAREE_IMAGE_DETAILS.get(image_path.stem.casefold())
    if details:
        return details[0]

    stem = re.sub(
        r"[-_\s]+photo[-_\s]+\d+$",
        "",
        image_path.stem,
        flags=re.IGNORECASE,
    )
    name = stem.replace("-", " ").replace("_", " ").title()
    if "saree" not in name.casefold():
        name = f"{name} Saree"
    return name[:140]


def fix_saree_catalog():
    with transaction.atomic():
        Product.objects.filter(
            category="Sarees",
        ).filter(
            Q(name__in=PLACEHOLDER_SAREE_NAMES)
            | Q(image_url__iendswith=".svg")
        ).delete()

        template_product = Product.objects.get(
            name=GULABI_SAREE_NAME,
            category="Sarees",
        )

        image_paths = sorted(
            path
            for path in CATALOG_DIRECTORY.iterdir()
            if path.is_file()
            and path.suffix.casefold() in SAREE_IMAGE_EXTENSIONS
            and path.stem.casefold() not in NON_SAREE_IMAGE_DETAILS
        )
        image_urls = [
            f"/static/boutique/images/catalog/{path.name}"
            for path in image_paths
        ]
        used_names = set()
        used_prices = set()
        reserved_prices = {
            details[1] for details in SAREE_IMAGE_DETAILS.values()
        }
        additional_price = Decimal("12500.00")

        for image_path, image_url in zip(image_paths, image_urls):
            image_details = SAREE_IMAGE_DETAILS.get(
                image_path.stem.casefold()
            )
            name = _saree_name_for_image(image_path)
            if name in used_names:
                base_name = name
                suffix = image_path.suffix[1:].upper()
                name = f"{base_name[:130]} ({suffix})"
                duplicate_number = 2
                while name in used_names:
                    suffix = f"{image_path.suffix[1:].upper()} {duplicate_number}"
                    name = f"{base_name[:140 - len(suffix) - 3]} ({suffix})"
                    duplicate_number += 1
            used_names.add(name)

            price = image_details[1] if image_details else None
            if price in used_prices:
                price = None
            if price is None:
                while (
                    additional_price in used_prices
                    or additional_price in reserved_prices
                ):
                    additional_price += Decimal("500.00")
                price = additional_price
                additional_price += Decimal("500.00")
            used_prices.add(price)

            product = Product.objects.filter(
                category="Sarees",
                image_url=image_url,
            ).first()
            if (
                product is None
                and image_path.stem.casefold() == "gulabi-banarasi-main"
            ):
                product = template_product

            if product is None:
                Product.objects.create(
                    name=name,
                    category="Sarees",
                    description=template_product.description,
                    price=price,
                    compare_at_price=template_product.compare_at_price,
                    image_url=image_url,
                    stock=template_product.stock,
                )
            else:
                Product.objects.filter(pk=product.pk).update(
                    name=name,
                    image_url=image_url,
                    price=price,
                )

        ProductImage.objects.filter(
            product__category="Sarees",
            image_url__in=image_urls,
        ).delete()


def fix_kurti_catalog():
    with transaction.atomic():
        Product.objects.filter(
            category__in=UPDATED_CATEGORIES,
        ).filter(
            Q(image_url__icontains=".svg")
            | Q(image_url__icontains="/audit/"),
        ).delete()

        image_paths = sorted(
            path
            for path in CATALOG_DIRECTORY.iterdir()
            if path.is_file()
            and path.suffix.casefold() in SAREE_IMAGE_EXTENSIONS
            and path.stem.casefold() in NEW_CATALOG_IMAGE_DETAILS
        )
        image_urls = {
            path: f"/static/boutique/images/catalog/{path.name}"
            for path in image_paths
        }

        for image_path, image_url in image_urls.items():
            name, category, price, description = NEW_CATALOG_IMAGE_DETAILS[
                image_path.stem.casefold()
            ]
            product = Product.objects.filter(image_url=image_url).first()
            if product is None:
                Product.objects.create(
                    name=name,
                    category=category,
                    description=description,
                    price=price,
                    image_url=image_url,
                    stock=5,
                )
            else:
                Product.objects.filter(pk=product.pk).update(
                    name=name,
                    category=category,
                    description=description,
                    price=price,
                )

        ProductImage.objects.filter(
            product__category__in=UPDATED_CATEGORIES,
            image_url__in=image_urls.values(),
        ).delete()


def fix_lehenga_jewellery_catalog():
    with transaction.atomic():
        Product.objects.filter(
            category__in=LEHENGA_JEWELLERY_CATEGORIES,
        ).filter(
            Q(image_url__icontains=".svg")
            | Q(image_url__icontains="/audit/"),
        ).delete()

        image_paths = sorted(
            path
            for path in CATALOG_DIRECTORY.iterdir()
            if path.is_file()
            and path.suffix.casefold() in SAREE_IMAGE_EXTENSIONS
            and path.stem.casefold() in LEHENGA_JEWELLERY_IMAGE_DETAILS
        )
        image_urls = {
            path: f"/static/boutique/images/catalog/{path.name}"
            for path in image_paths
        }

        for image_path, image_url in image_urls.items():
            name, category, price, description = (
                LEHENGA_JEWELLERY_IMAGE_DETAILS[
                    image_path.stem.casefold()
                ]
            )
            product = Product.objects.filter(image_url=image_url).first()
            if product is None:
                Product.objects.create(
                    name=name,
                    category=category,
                    description=description,
                    price=price,
                    image_url=image_url,
                    stock=5,
                )
            else:
                Product.objects.filter(pk=product.pk).update(
                    name=name,
                    category=category,
                    description=description,
                    price=price,
                )

        ProductImage.objects.filter(
            product__category__in=LEHENGA_JEWELLERY_CATEGORIES,
            image_url__in=image_urls.values(),
        ).delete()


if __name__ == "__main__":
    call_command("migrate")
    fix_lehenga_jewellery_catalog()
