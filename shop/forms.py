import re

from django import forms

from .models import Order


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["name", "phone", "email", "address", "city", "state", "pincode", "notes"]
        labels = {
            "name": "Full name",
            "phone": "Mobile number",
            "email": "Email (optional)",
            "address": "Delivery address",
            "city": "City or town",
            "state": "State",
            "pincode": "Pincode",
            "notes": "Note for the shop (optional)",
        }
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3, "autocomplete": "street-address"}),
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "phone": forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "tel", "placeholder": "10 digit number"}),
            "pincode": forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "postal-code", "maxlength": 6}),
            "city": forms.TextInput(attrs={"autocomplete": "address-level2"}),
            "state": forms.TextInput(attrs={"autocomplete": "address-level1"}),
        }

    def clean_phone(self):
        raw = re.sub(r"[\s\-]", "", self.cleaned_data["phone"])
        raw = re.sub(r"^(\+91|91|0)(?=\d{10}$)", "", raw)
        if not re.fullmatch(r"[6-9]\d{9}", raw):
            raise forms.ValidationError("Enter a valid 10 digit mobile number.")
        return raw

    def clean_pincode(self):
        pin = self.cleaned_data["pincode"].strip()
        if not re.fullmatch(r"\d{6}", pin):
            raise forms.ValidationError("Enter a 6 digit pincode.")
        return pin


class TrackForm(forms.Form):
    number = forms.CharField(label="Order number", max_length=12, widget=forms.TextInput(attrs={"placeholder": "FW123456"}))
    phone = forms.CharField(label="Mobile number", max_length=15, widget=forms.TextInput(attrs={"inputmode": "numeric"}))

    def clean_number(self):
        return self.cleaned_data["number"].strip().upper()

    def clean_phone(self):
        raw = re.sub(r"\D", "", self.cleaned_data["phone"])
        return raw[-10:]
