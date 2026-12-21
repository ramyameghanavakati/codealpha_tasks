from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "email"]


class CheckoutForm(forms.Form):
    full_name = forms.CharField(max_length=120)
    email = forms.EmailField()
    phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
    )
    address = forms.CharField(
        max_length=250, widget=forms.TextInput(attrs={"autocomplete": "street-address"})
    )
    city = forms.CharField(max_length=100)
    postal_code = forms.CharField(
        max_length=12,
        label="PIN code",
        widget=forms.TextInput(attrs={"autocomplete": "postal-code", "inputmode": "numeric"}),
    )
    payment_method = forms.ChoiceField(choices=[("cod", "Cash on delivery")])
