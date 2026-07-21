from django.urls import path
from . import views

urlpatterns = [
    path("ussd/", views.ussd_callback, name="ussd_callback"),
    path("sms/", views.sms_callback, name="sms_callback"),
]