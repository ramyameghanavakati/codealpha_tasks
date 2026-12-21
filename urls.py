from django.urls import path

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path("products/<int:product_id>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart, name="cart"),
    path("cart/add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path("cart/update/<int:product_id>/", views.update_cart, name="update_cart"),
    path("cart/remove/<int:product_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("account/orders/", views.my_orders, name="my_orders"),
    path(
        "account/orders/<int:order_id>/",
        views.order_detail,
        name="order_detail",
    ),
    path("orders/<int:order_id>/confirmation/", views.order_success, name="order_success"),
    path("account/login/", views.sign_in, name="login"),
    path("account/signup/", views.sign_up, name="signup"),
    path("account/logout/", views.sign_out, name="logout"),
]
