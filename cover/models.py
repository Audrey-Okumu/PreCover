from django.core.validators import RegexValidator
from django.db import models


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