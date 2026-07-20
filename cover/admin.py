from django.contrib import admin

from .models import InsuredUser, Region


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ("name", "latitude", "longitude", "is_coastal", "created_at")
    list_filter = ("is_coastal",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(InsuredUser)
class InsuredUserAdmin(admin.ModelAdmin):
    list_display = (
        "phone_number",
        "name",
        "region",
        "risk_category",
        "crop_type",
        "created_at",
    )
    list_filter = ("risk_category", "region", "crop_type")
    search_fields = ("phone_number", "name")
    ordering = ("-created_at",)