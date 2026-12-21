from decimal import Decimal

from django.conf import settings
from django.db import models


PRODUCT_CATEGORIES = (
    "Sarees",
    "Kurtis",
    "Kurta Sets",
    "Anarkalis",
    "Lehengas",
    "Jewellery",
)


class Product(models.Model):
    CATEGORY_CHOICES = [(category, category) for category in PRODUCT_CATEGORIES]

    name = models.CharField(max_length=140)
    category = models.CharField(max_length=60, choices=CATEGORY_CHOICES)
    description = models.TextField()
    price = models.DecimalField(max_digits=9, decimal_places=2)
    compare_at_price = models.DecimalField(
        max_digits=9, decimal_places=2, blank=True, null=True
    )
    image_url = models.CharField(max_length=500)
    stock = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_featured", "name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    category__in=PRODUCT_CATEGORIES
                ),
                name="product_category_is_supported",
            )
        ]

    def __str__(self):
        return self.name

    @property
    def discount_percent(self):
        if not self.compare_at_price or self.compare_at_price <= self.price:
            return 0
        return int(
            (self.compare_at_price - self.price) * 100
            / self.compare_at_price
        )


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="gallery_images",
    )
    image_url = models.CharField(max_length=500)
    alt_text = models.CharField(max_length=200, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]

    def __str__(self):
        return f"{self.product.name} image {self.sort_order + 1}"


class Order(models.Model):
    PAYMENT_COD = "cod"
    PAYMENT_CHOICES = [(PAYMENT_COD, "Cash on delivery")]
    STATUS_PENDING = "pending"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="boutique_orders",
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.CharField(max_length=250)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=12)
    shipping_address = models.TextField(blank=True, default="")
    total_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    payment_method = models.CharField(max_length=12, choices=PAYMENT_CHOICES)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} — {self.full_name}"

    @property
    def total(self):
        if self.total_amount:
            return self.total_amount
        return sum(
            (item.line_total for item in self.items.all()),
            start=Decimal("0.00"),
        )


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True
    )
    product_name = models.CharField(max_length=140)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=9, decimal_places=2)

    @property
    def price(self):
        return self.unit_price

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.quantity} × {self.product_name}"
