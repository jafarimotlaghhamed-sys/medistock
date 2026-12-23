from django.urls import path
from . import workspace as views
from .operations import operation

urlpatterns = [
    path("catalog/", views.catalog, name="catalog"),
    path("catalog/detail/", views.item, name="item"),
    path("batches/", views.batches, name="batches"),
    path("batches/detail/", views.batch, name="batch"),
    path("movements/", views.history, name="history"),
    path("movements/detail/", views.movement, name="movement"),
    path("alerts/low/", views.catalog, {"alerts": True}, name="low_alerts"),
    path("alerts/expiry/", views.batches, {"alerts": True}, name="expiry_alerts"),
    path("catalog/create/", operation, {"op": "catalog_create"}, name="catalog_create"),
    path("catalog/edit/", operation, {"op": "catalog_edit"}, name="catalog_edit"),
    path("catalog/delete/", operation, {"op": "catalog_delete"}, name="catalog_delete"),
    path("stock/receive/", operation, {"op": "receive"}, name="receive"),
    path("stock/new-lot/", operation, {"op": "receive_new"}, name="receive_new"),
    path("stock/issue/", operation, {"op": "issue"}, name="issue"),
    path("stock/dispose/", operation, {"op": "dispose"}, name="dispose"),
]
