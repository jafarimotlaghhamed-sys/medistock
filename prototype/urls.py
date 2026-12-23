from django.urls import path

from accounts.views import select_language
from . import views

urlpatterns = [
    path("", views.overview, name="demo_overview"),
    path("lots/", views.inventory, name="demo_inventory"),
    path("receipt/", views.receipt, name="demo_receipt"),
    path("language/", select_language, name="set_language"),
]
