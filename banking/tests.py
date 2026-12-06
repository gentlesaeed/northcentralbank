from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Account, Transaction


class BankingWorkflowTests(TestCase):
    def test_public_landing_page_renders(self):
        self.client.logout()
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "banking/home.html")

    def setUp(self):
        self.user = User.objects.create_user(username="customer", password="StrongPassword123!")
        self.client.force_login(self.user)
        self.checking = Account.objects.create(
            user=self.user,
            holder_name="Customer",
            account_type=Account.AccountType.CHECKING,
            balance=Decimal("100.00"),
        )
        self.savings = Account.objects.create(
            user=self.user,
            holder_name="Customer",
            account_type=Account.AccountType.SAVINGS,
            balance=Decimal("25.00"),
        )

    def test_transfer_moves_funds_and_records_transaction(self):
        response = self.client.post(
            reverse("transfers"),
            {
                "source_account": self.checking.pk,
                "destination_account": self.savings.pk,
                "amount": "30.00",
            },
        )

        self.assertRedirects(response, reverse("transactions"))
        self.checking.refresh_from_db()
        self.savings.refresh_from_db()
        self.assertEqual(self.checking.balance, Decimal("70.00"))
        self.assertEqual(self.savings.balance, Decimal("55.00"))
        self.assertEqual(Transaction.objects.filter(user=self.user).count(), 1)

    def test_transfer_rejects_insufficient_funds_without_changing_balances(self):
        response = self.client.post(
            reverse("transfers"),
            {
                "source_account": self.checking.pk,
                "destination_account": self.savings.pk,
                "amount": "100.01",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.checking.refresh_from_db()
        self.savings.refresh_from_db()
        self.assertEqual(self.checking.balance, Decimal("100.00"))
        self.assertEqual(self.savings.balance, Decimal("25.00"))
        self.assertFalse(Transaction.objects.exists())

    def test_customers_cannot_transfer_between_another_users_accounts(self):
        other_user = User.objects.create_user(username="other", password="StrongPassword123!")
        other_account = Account.objects.create(
            user=other_user,
            holder_name="Other",
            account_type=Account.AccountType.CHECKING,
            balance=Decimal("50.00"),
        )
        response = self.client.post(
            reverse("transfers"),
            {
                "source_account": self.checking.pk,
                "destination_account": other_account.pk,
                "amount": "10.00",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.checking.refresh_from_db()
        other_account.refresh_from_db()
        self.assertEqual(self.checking.balance, Decimal("100.00"))
        self.assertEqual(other_account.balance, Decimal("50.00"))
        self.assertFalse(Transaction.objects.exists())

    def test_registration_signs_in_new_customer(self):
        self.client.logout()
        response = self.client.post(
            reverse("register"),
            {
                "username": "new-customer",
                "first_name": "New",
                "last_name": "Customer",
                "email": "new@example.com",
                "password1": "a-very-strong-test-password",
                "password2": "a-very-strong-test-password",
            },
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(User.objects.filter(username="new-customer").exists())

    def test_all_customer_pages_render(self):
        page_names = (
            "dashboard",
            "accounts",
            "transfers",
            "checking_savings",
            "transactions",
            "loans",
            "upgrade",
            "security",
            "reports",
            "settings",
        )

        for page_name in page_names:
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name))
                self.assertEqual(response.status_code, 200)

    def test_account_creation_records_opening_deposit(self):
        response = self.client.post(
            reverse("accounts"),
            {"account_type": Account.AccountType.SAVINGS, "opening_balance": "42.50"},
        )

        self.assertRedirects(response, reverse("accounts"))
        account = Account.objects.get(
            user=self.user,
            account_type=Account.AccountType.SAVINGS,
            balance=Decimal("42.50"),
        )
        self.assertEqual(account.balance, Decimal("42.50"))
        self.assertEqual(Transaction.objects.get().amount, Decimal("42.50"))


class StaffDashboardTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="staff", password="StrongPassword123!", is_staff=True
        )
        self.customer = User.objects.create_user(
            username="customer", password="StrongPassword123!"
        )
        self.account = Account.objects.create(
            user=self.customer,
            holder_name="Customer",
            account_type=Account.AccountType.CHECKING,
            balance=Decimal("125.00"),
        )

    def test_staff_dashboard_renders_account_summary(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("admin_balance_adjustment"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Staff dashboard")
        self.assertContains(response, "$125.00")
        self.assertContains(response, "customer")

    def test_non_staff_users_cannot_open_staff_dashboard(self):
        self.client.force_login(self.customer)

        response = self.client.get(reverse("admin_balance_adjustment"))

        self.assertRedirects(response, reverse("dashboard"))

    def test_staff_adjustment_returns_to_staff_dashboard_and_is_recorded(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("admin_balance_adjustment"),
            {
                "account_id": self.account.pk,
                "action": "credit",
                "amount": "25.00",
                "reason": "Correction",
            },
        )

        self.assertRedirects(response, reverse("admin_balance_adjustment"))
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal("150.00"))
        adjustment = Transaction.objects.get(kind=Transaction.Kind.ADMIN_CREDIT)
        self.assertEqual(adjustment.adjusted_by, self.staff)
        self.assertEqual(adjustment.reason, "Correction")

        dashboard = self.client.get(reverse("admin_balance_adjustment"))

        self.assertContains(dashboard, "Correction")
        self.assertContains(dashboard, "customer")


class LoginPageStylingTests(TestCase):
    def test_two_factor_login_uses_site_stylesheet_and_auth_layout(self):
        response = self.client.get(reverse("two_factor:login"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "two_factor/_base.html")
        self.assertContains(response, 'href="/static/banking/site.css"')
        self.assertContains(response, 'class="auth-shell"')
        self.assertContains(response, "Enter your credentials.")
        self.assertContains(response, "Username or email")
        self.assertContains(
            response,
            "Username and email are case-insensitive; passwords are case-sensitive.",
        )

    def test_login_accepts_username_and_email(self):
        user = User.objects.create_user(
            username="customer",
            email="customer@example.com",
            password="StrongPassword123!",
        )
        login_url = reverse("two_factor:login")

        for identifier in (
            user.username,
            user.username.upper(),
            user.email,
            user.email.upper(),
        ):
            with self.subTest(identifier=identifier):
                self.client.get(login_url)
                response = self.client.post(
                    login_url,
                    {
                        "banking_login_view-current_step": "auth",
                        "auth-username": identifier,
                        "auth-password": "StrongPassword123!",
                    },
                )

                self.assertRedirects(response, reverse("dashboard"))
                self.assertEqual(
                    self.client.session.get("_auth_user_id"), str(user.pk)
                )
                self.client.logout()

    def test_login_rejects_an_email_shared_by_multiple_users(self):
        User.objects.create_user(
            username="first-customer",
            email="shared@example.com",
            password="StrongPassword123!",
        )
        User.objects.create_user(
            username="second-customer",
            email="shared@example.com",
            password="StrongPassword123!",
        )

        login_url = reverse("two_factor:login")
        self.client.get(login_url)
        response = self.client.post(
            login_url,
            {
                "banking_login_view-current_step": "auth",
                "auth-username": "shared@example.com",
                "auth-password": "StrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.client.session.get("_auth_user_id"))
        self.assertContains(response, "Please enter a correct")

    def test_login_rejects_ambiguous_case_insensitive_usernames(self):
        User.objects.create_user(
            username="case-customer", password="StrongPassword123!"
        )
        User.objects.create_user(
            username="Case-Customer", password="StrongPassword123!"
        )

        login_url = reverse("two_factor:login")
        self.client.get(login_url)
        response = self.client.post(
            login_url,
            {
                "banking_login_view-current_step": "auth",
                "auth-username": "CASE-CUSTOMER",
                "auth-password": "StrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.client.session.get("_auth_user_id"))
        self.assertContains(response, "Please enter a correct")

    def test_login_password_remains_case_sensitive(self):
        User.objects.create_user(
            username="customer",
            password="StrongPassword123!",
        )

        login_url = reverse("two_factor:login")
        self.client.get(login_url)
        response = self.client.post(
            login_url,
            {
                "banking_login_view-current_step": "auth",
                "auth-username": "CUSTOMER",
                "auth-password": "strongpassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.client.session.get("_auth_user_id"))
        self.assertContains(response, "Please enter a correct")

    def test_superuser_can_reach_admin_using_email_login(self):
        User.objects.create_superuser(
            username="site-admin",
            email="admin@example.com",
            password="StrongPassword123!",
        )
        login_url = reverse("two_factor:login")
        self.client.get(login_url, {"next": "/admin/"})
        response = self.client.post(
            login_url,
            {
                "banking_login_view-current_step": "auth",
                "auth-username": "admin@example.com",
                "auth-password": "StrongPassword123!",
                "next": "/admin/",
            },
        )

        self.assertRedirects(response, "/admin/")
        self.assertEqual(self.client.get("/admin/").status_code, 200)
