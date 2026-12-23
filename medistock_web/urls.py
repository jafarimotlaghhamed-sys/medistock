from django.contrib.auth import views as auth_views
from django.urls import include, path
from inventory.workspace import dashboard
from accounts.views import select_language

from inventory.views import summary

urlpatterns = [
    path("inventory/summary/", summary, name="inventory_summary"),
    path("inventory/", include("inventory.urls")),
    path("", dashboard, name="home"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("language/", select_language, name="set_language"),
]
