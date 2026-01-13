from django.urls import path
from . import views, offer_views
from . import rfq_views

urlpatterns = [
    path("", views.dashboard, name="portal_dashboard"),
    path("login/", views.portal_login, name="portal_login"),
    path("logout/", views.portal_logout, name="portal_logout"),

    path("rfq/", rfq_views.rfq_list, name="portal_rfq_list"),
    path("rfq/<int:pk>/", rfq_views.rfq_detail, name="portal_rfq_detail"),
    path("rfq/<int:pk>/status/", rfq_views.rfq_update_status, name="portal_rfq_update_status"),
    path("rfq/<int:pk>/upload/", rfq_views.rfq_upload_attachments, name="portal_rfq_upload"),
    path("rfq/export/excel/", rfq_views.rfq_export_excel, name="portal_rfq_export_excel"),


    path("rfq/<int:pk>/offer/create/", offer_views.offer_create_from_rfq, name="portal_offer_create_from_rfq"),
    path("offers/<int:pk>/", offer_views.offer_detail, name="portal_offer_detail"),
    path("offers/<int:pk>/pdf/", offer_views.offer_export_pdf, name="portal_offer_pdf"),




]
