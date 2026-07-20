from django.contrib import admin

from .models import Claim, InsuredUser, Policy, Region, RiskAlert 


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

@admin.register(RiskAlert)
class RiskAlertAdmin(admin.ModelAdmin):
    list_display = (
        "title", "region", "cover_type", "premium_amount",
        "expires_at", "sms_sent_at", "recipients_count",
    )
    list_filter = ("region", "cover_type")
    ordering = ("-created_at",)

@admin.register(Policy)
class PolicyAdmin(admin.ModelAdmin):
    list_display = ("reference_code", "user", "status", "end_date")
    list_filter = ("status",)
    ordering = ("-end_date",)

@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = ("policy", "status", "date_filed", "resolved_at", "risk_score")
    list_filter = ("status",)
    search_fields = ("policy__reference_code", "policy__user__phone_number")
    ordering = ("-date_filed",)