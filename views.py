from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, SignUpForm
from .models import Order, OrderItem, Product


def home(request):
    products = Product.objects.prefetch_related("gallery_images")
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    sort_by = request.GET.get("sort", "featured").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__icontains=query)
        )
    if category:
        products = products.filter(category=category)
    if sort_by == "price-low":
        products = products.order_by("price", "name")
    elif sort_by == "price-high":
        products = products.order_by("-price", "name")
    elif sort_by == "newest":
        products = products.order_by("-created_at", "name")
    else:
        sort_by = "featured"
    categories = [category for category, _ in Product.CATEGORY_CHOICES]
    return render(
        request,
        "boutique/index.html",
        {
            "products": products,
            "categories": categories,
            "query": query,
            "active_category": category,
            "sort_by": sort_by,
        },
    )


def product_detail(request, product_id):
    product = get_object_or_404(
        Product.objects.prefetch_related("gallery_images"),
        pk=product_id,
    )
    related_products = (
        Product.objects.filter(category=product.category)
        .exclude(pk=product.pk)
        .prefetch_related("gallery_images")[:4]
    )
    return render(
        request,
        "boutique/product_detail.html",
        {"product": product, "related_products": related_products},
    )


@login_required
def my_orders(request):
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related("items")
        .order_by("-created_at")
    )
    return render(request, "boutique/orders.html", {"orders": orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        pk=order_id,
        user=request.user,
    )
    return render(request, "boutique/order_detail.html", {"order": order})


def _cart_products(request):
    cart = request.session.get("cart", {})
    products = Product.objects.filter(pk__in=cart.keys())
    items = []
    total = Decimal("0.00")
    for product in products:
        quantity = int(cart.get(str(product.pk), 0))
        if quantity < 1:
            continue
        line_total = product.price * quantity
        items.append({"product": product, "quantity": quantity, "line_total": line_total})
        total += line_total
    return items, total


def _safe_redirect(request, destination, fallback="home"):
    if destination and url_has_allowed_host_and_scheme(
        destination,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(destination)
    return redirect(fallback)


def cart(request):
    items, total = _cart_products(request)
    return render(request, "boutique/cart.html", {"items": items, "total": total})


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if product.stock < 1:
        messages.error(request, "This piece is currently out of stock.")
        return _safe_redirect(request, request.POST.get("next"))
    try:
        requested = max(1, int(request.POST.get("quantity", "1")))
    except (TypeError, ValueError):
        requested = 1
    cart = request.session.get("cart", {})
    key = str(product.pk)
    cart[key] = min(int(cart.get(key, 0)) + requested, product.stock)
    request.session["cart"] = cart
    messages.success(request, f"{product.name} has been added to your bag.")
    return _safe_redirect(request, request.POST.get("next"))


@require_POST
def update_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    cart = request.session.get("cart", {})
    key = str(product.pk)
    try:
        quantity = int(request.POST.get("quantity", "0"))
    except (TypeError, ValueError):
        quantity = 0
    if quantity <= 0 or product.stock <= 0:
        cart.pop(key, None)
    else:
        cart[key] = min(quantity, product.stock)
    request.session["cart"] = cart
    return redirect("cart")


@require_POST
def remove_from_cart(request, product_id):
    cart = request.session.get("cart", {})
    cart.pop(str(product_id), None)
    request.session["cart"] = cart
    return redirect("cart")


def sign_up(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome to The Wishlist.")
        return redirect("home")
    return render(request, "boutique/signup.html", {"form": form})


def sign_in(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return _safe_redirect(
            request, request.POST.get("next") or request.GET.get("next")
        )
    return render(request, "boutique/login.html", {"form": form})


@require_POST
def sign_out(request):
    logout(request)
    return redirect("home")


def checkout(request):
    items, total = _cart_products(request)
    if not items:
        messages.info(request, "Your bag is waiting for something beautiful.")
        return redirect("cart")
    initial = {}
    if request.user.is_authenticated:
        initial = {
            "full_name": request.user.get_full_name(),
            "email": request.user.email,
        }
    form = CheckoutForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        cart_quantities = request.session.get("cart", {})
        try:
            with transaction.atomic():
                locked_products = {
                    str(product.pk): product
                    for product in Product.objects.select_for_update().filter(
                        pk__in=cart_quantities.keys()
                    )
                }
                for key, quantity in cart_quantities.items():
                    product = locked_products.get(key)
                    if product is None or int(quantity) > product.stock:
                        raise ValueError(
                            "A piece in your bag is no longer available in that quantity."
                        )

                order_total = sum(
                    (
                        locked_products[key].price * int(quantity)
                        for key, quantity in cart_quantities.items()
                    ),
                    start=Decimal("0.00"),
                )
                shipping_address = ", ".join(
                    (
                        form.cleaned_data["address"],
                        form.cleaned_data["city"],
                        form.cleaned_data["postal_code"],
                    )
                )
                order = Order.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    shipping_address=shipping_address,
                    total_amount=order_total,
                    **form.cleaned_data,
                )
                for key, quantity in cart_quantities.items():
                    product = locked_products[key]
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        quantity=int(quantity),
                        unit_price=product.price,
                    )
                    product.stock -= int(quantity)
                    product.save(update_fields=["stock"])
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect("cart")
        request.session["cart"] = {}
        request.session["last_order_id"] = order.pk
        return redirect("order_success", order_id=order.pk)
    return render(
        request,
        "boutique/checkout.html",
        {"form": form, "items": items, "total": total},
    )


def order_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    is_owner = request.user.is_authenticated and order.user_id == request.user.pk
    if not is_owner and request.session.get("last_order_id") != order.pk:
        from django.http import Http404

        raise Http404
    return render(request, "boutique/order_success.html", {"order": order})
