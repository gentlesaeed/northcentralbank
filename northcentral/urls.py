from django.contrib import admin
from django.urls import include, path
from two_factor.urls import urlpatterns as tf_urls

from banking.views import BankingLoginView


two_factor_patterns, two_factor_app_name = tf_urls
two_factor_patterns = [
    path("account/login/", BankingLoginView.as_view(), name="login")
    if pattern.name == "login"
    else pattern
    for pattern in two_factor_patterns
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include((two_factor_patterns, two_factor_app_name))),
    path("", include("banking.urls"))
]
