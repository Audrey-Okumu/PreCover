from django.core.validators import RegexValidator
from django.db import models
import random
import string

# Region model to store different regions in Kenya

class Region(models.Model):
    name = models.CharField(max_length=50, unique=True)

    latitude = models.DecimalField(max_digits=8, decimal_places=5)
    longitude = models.DecimalField(max_digits=8, decimal_places=5)

    is_coastal = models.BooleanField(
        default=False,
        help_text="If true, marine weather checks (for fishermen) will run against this region."
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class RiskCategory(models.TextChoices):
    FARMER = "Farmer", "Farmer"
    FISHERMAN = "Fisherman", "Fisherman"
    RIDER = "Rider", "Rider"
    TRADER = "Trader", "Trader"


class CropType(models.TextChoices):
    MAIZE = "Maize", "Maize"
    TEA = "Tea", "Tea"
    COFFEE = "Coffee", "Coffee"
    BEANS = "Beans", "Beans"
    OTHER = "Other", "Other"


phone_validator = RegexValidator(
    regex=r"^\+254\d{9}$",
    message="Phone number must be in +254XXXXXXXXX format (9 digits after +254)."
)

# InsuredUser model to store information about insured users

class InsuredUser(models.Model):
    phone_number = models.CharField(
        max_length=15,
        unique=True,
        validators=[phone_validator],
        help_text="Phone number stored in +254XXXXXXXXX format."
    )
    name = models.CharField(max_length=100, blank=True, default="")

    region = models.ForeignKey(
        Region,
        on_delete=models.PROTECT,
        related_name="users"
    )

    risk_category = models.CharField(
        max_length=20,
        choices=RiskCategory.choices
    )

    # Only meaningful when risk_category == FARMER.
    # Left blank for all other categories.
    crop_type = models.CharField(
        max_length=20,
        choices=CropType.choices,
        blank=True,
        default=""
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.phone_number = self.normalize_phone(self.phone_number)
        super().save(*args, **kwargs)

    @staticmethod
    def normalize_phone(phone):
        phone = phone.strip().replace(" ", "")
        if phone.startswith("07") or phone.startswith("01"):
            phone = "+254" + phone[1:]
        elif phone.startswith("7") or phone.startswith("1"):
            phone = "+254" + phone
        elif phone.startswith("254"):
            phone = "+" + phone
        return phone

    def __str__(self):
        return f"{self.phone_number} - {self.name or 'Unnamed User'} ({self.risk_category})"
    
# CoverType model to define different types of insurance covers
    
class CoverType(models.TextChoices):
    FLOOD = "Flood", "Flood"
    DROUGHT = "Drought", "Drought"
    ROUGH_SEAS = "Rough Seas", "Rough Seas"
    HAZARDOUS_ROADS = "Hazardous Roads", "Hazardous Roads"
    MARKET_CRASH = "Market Crash", "Market Crash"

# RiskAlert model to store information about risk alerts and insurance offers

class RiskAlert(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField()

    region = models.ForeignKey(
        Region,
        on_delete=models.PROTECT,
        related_name="risk_alerts"
    )

    cover_type = models.CharField(
        max_length=20,
        choices=CoverType.choices
    )

    premium_amount = models.DecimalField(max_digits=8, decimal_places=2)
    cover_duration_days = models.PositiveIntegerField(default=7)

    # When the offer itself stops being purchasable via USSD
    expires_at = models.DateTimeField()

    sms_sent_at = models.DateTimeField(null=True, blank=True)
    recipients_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_purchasable(self):
        from django.utils import timezone
        return timezone.now() < self.expires_at

    def __str__(self):
        return f"{self.title} ({self.region})"
    

class PolicyStatus(models.TextChoices):
    ACTIVE = "Active", "Active"
    EXPIRED = "Expired", "Expired"
    CLAIMED = "Claimed", "Claimed"


def generate_reference_code():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=8))

# Policy model to store information about purchased insurance policies
class Policy(models.Model):
    user = models.ForeignKey(
        InsuredUser,
        on_delete=models.PROTECT,
        related_name="policies"
    )
    risk_alert = models.ForeignKey(
        RiskAlert,
        on_delete=models.PROTECT,
        related_name="policies"
    )

    reference_code = models.CharField(
        max_length=10,
        unique=True,
        default=generate_reference_code,
        editable=False
    )

    premium_paid = models.DecimalField(max_digits=8, decimal_places=2)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    status = models.CharField(
        max_length=10,
        choices=PolicyStatus.choices,
        default=PolicyStatus.ACTIVE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["end_date"]

    def __str__(self):
        return f"{self.reference_code} - {self.user.phone_number} ({self.status})"


# ClaimStatus model to define the status of insurance claims   
class ClaimStatus(models.TextChoices):
    PENDING = "Pending", "Pending"
    APPROVED = "Approved", "Approved"
    REJECTED = "Rejected", "Rejected"


class Claim(models.Model):
    policy = models.ForeignKey(
        Policy,
        on_delete=models.PROTECT,
        related_name="claims"
    )

    description = models.TextField(
        help_text="What happened, as reported by the user via SMS/USSD."
    )

    status = models.CharField(
        max_length=10,
        choices=ClaimStatus.choices,
        default=ClaimStatus.PENDING
    )

    risk_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Plausibility/fraud score, populated by future scoring logic."
    )

    date_filed = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date_filed"]

    def save(self, *args, **kwargs):
        if self.status == ClaimStatus.APPROVED:
            self.policy.status = PolicyStatus.CLAIMED
            self.policy.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Claim on {self.policy.reference_code} ({self.status})"