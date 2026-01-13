from django.urls import path
from . import views

urlpatterns = [
    path("cerere-oferta/", views.rfq_create, name="rfq_create"),
    path("cerere-oferta/trimis/", views.rfq_thanks, name="rfq_thanks"),
]
