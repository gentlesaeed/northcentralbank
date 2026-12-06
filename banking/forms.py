from decimal import Decimal

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Account, LoanApplication, UpgradeRequest


class UsernameOrEmailAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Username or email"
        self.fields["username"].help_text = (
            "Username and email are case-insensitive; passwords are case-sensitive."
        )

    def clean(self):
        username = self.cleaned_data.get("username")
        if username:
            user_model = get_user_model()
            manager = user_model._default_manager
            username_field = user_model.USERNAME_FIELD

            if "@" in username:
                email_matches = list(
                    manager.filter(email__iexact=username)
                    .order_by("pk")
                    .values_list(username_field, flat=True)[:2]
                )
                if len(email_matches) == 1:
                    username = email_matches[0]

            exact_match = manager.filter(**{username_field: username}).exists()
            if not exact_match:
                username_matches = list(
                    manager.filter(**{f"{username_field}__iexact": username})
                    .order_by("pk")
                    .values_list(username_field, flat=True)[:2]
                )
                if len(username_matches) == 1:
                    username = username_matches[0]

            self.cleaned_data["username"] = username
        return super().clean()


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(max_length=254)
    first_name = forms.CharField(max_length=150, strip=True)
    last_name = forms.CharField(max_length=150, strip=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")


class AccountForm(forms.Form):
    account_type = forms.ChoiceField(choices=Account.AccountType.choices)
    opening_balance = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        initial=Decimal("0.00"),
        help_text="Optional opening balance for this simulated account.",
    )


class TransferForm(forms.Form):
    source_account = forms.ModelChoiceField(queryset=Account.objects.none())
    destination_account = forms.ModelChoiceField(queryset=Account.objects.none())
    amount = forms.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        accounts = Account.objects.filter(user=user)
        self.fields["source_account"].queryset = accounts
        self.fields["destination_account"].queryset = accounts

    def clean(self):
        cleaned_data = super().clean()
        source = cleaned_data.get("source_account")
        destination = cleaned_data.get("destination_account")
        if source and destination and source.pk == destination.pk:
            self.add_error("destination_account", "Choose a different destination account.")
        return cleaned_data


class LoanApplicationForm(forms.ModelForm):
    class Meta:
        model = LoanApplication
        fields = ("loan_type", "amount", "purpose", "term_months")
        widgets = {
            "purpose": forms.TextInput(attrs={"placeholder": "What is the loan for?"}),
        }

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount < Decimal("500.00") or amount > Decimal("50000.00"):
            raise forms.ValidationError("Request an amount between $500 and $50,000.")
        return amount

    def clean_purpose(self):
        purpose = self.cleaned_data["purpose"].strip()
        if not purpose:
            raise forms.ValidationError("Enter a brief purpose for your request.")
        return purpose


class UpgradeRequestForm(forms.Form):
    requested_tier = forms.ChoiceField(choices=UpgradeRequest.Tier.choices)
