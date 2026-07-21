from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from .models import InsuredUser, Region, RiskCategory, CropType , RiskAlert, Policy

from django.utils import timezone

@csrf_exempt
def ussd_callback(request):
    session_id = request.POST.get("sessionId", "")
    phone_number = request.POST.get("phoneNumber", "")
    text = request.POST.get("text", "")

    normalized_phone = InsuredUser.normalize_phone(phone_number)
    user = InsuredUser.objects.filter(phone_number=normalized_phone).first()

    if user is None:
        response = handle_registration(text, normalized_phone)
    else:
        response = handle_main_menu(text, user)

    return HttpResponse(response, content_type="text/plain")

def handle_registration(text, phone_number):
    parts = text.split("*") if text else []

    if len(parts) == 0:
        return "CON Welcome to PreCover!\nLet's get you set up.\nEnter your name:"

    if len(parts) == 1:
        regions = Region.objects.all()
        options = "\n".join(f"{i+1}. {r.name}" for i, r in enumerate(regions))
        return f"CON Select your region:\n{options}"

    if len(parts) == 2:
        return (
            "CON What best describes you?\n"
            "1. Farmer\n2. Fisherman\n3. Rider\n4. Trader"
        )

    if len(parts) == 3:
        if not parts[2].isdigit():
            return "END Invalid selection. Please dial again and enter the number shown."

        category_map = {
            "1": RiskCategory.FARMER,
            "2": RiskCategory.FISHERMAN,
            "3": RiskCategory.RIDER,
            "4": RiskCategory.TRADER,
        }
        selected_category = category_map.get(parts[2])

        if selected_category is None:
            return "END Invalid selection. Please dial again and enter the number shown."

        if selected_category == RiskCategory.FARMER:
            return (
                "CON What crop do you grow?\n"
                "1. Maize\n2. Tea\n3. Coffee\n4. Beans\n5. Other"
            )
        else:
            return finish_registration(parts, phone_number, selected_category, crop_type="")

    if len(parts) == 4:
        crop_map = {
            "1": CropType.MAIZE,
            "2": CropType.TEA,
            "3": CropType.COFFEE,
            "4": CropType.BEANS,
            "5": CropType.OTHER,
        }
        selected_crop = crop_map.get(parts[3], "")
        return finish_registration(parts, phone_number, RiskCategory.FARMER, selected_crop)

    return "END Something went wrong. Please try again."

def finish_registration(parts, phone_number, category, crop_type):
    name = parts[0]
    regions = list(Region.objects.all())
    region_index = int(parts[1]) - 1
    selected_region = regions[region_index]

    InsuredUser.objects.create(
        phone_number=phone_number,
        name=name,
        region=selected_region,
        risk_category=category,
        crop_type=crop_type,
    )

    return "END Registration complete! You'll now receive alerts for your area. Dial back in anytime to buy cover."

from django.utils import timezone


def handle_main_menu(text, user):
    parts = text.split("*") if text else []

    if len(parts) == 0:
        return (
            "CON Welcome back to PreCover!\n"
            "1. Buy Cover\n"
            "2. Check My Policies\n"
            "3. File a Claim"
        )

    if not parts[0].isdigit():
        return "END Invalid selection. Please dial again."

    if parts[0] == "1":
        return handle_buy_cover(parts, user)
    elif parts[0] == "2":
        return handle_check_policies(user)
    elif parts[0] == "3":
        return "END Claim filing via USSD is coming soon. Please text CLAIM to this number instead."
    else:
        return "END Invalid selection. Please dial again."


def handle_buy_cover(parts, user):
    matching_alerts = list(
        RiskAlert.objects.filter(
            region=user.region,
            expires_at__gt=timezone.now(),
        )
    )

    if len(parts) == 1:
        if not matching_alerts:
            return "END No cover is currently available in your area. Please check back later."

        options = "\n".join(
            f"{i+1}. {a.cover_type} - KES {a.premium_amount} ({a.cover_duration_days} days)"
            for i, a in enumerate(matching_alerts)
        )
        return f"CON Available cover for {user.region.name}:\n{options}"

    if len(parts) == 2:
        if not parts[1].isdigit():
            return "END Invalid selection. Please dial again."

        index = int(parts[1]) - 1
        if index < 0 or index >= len(matching_alerts):
            return "END Invalid selection. Please dial again."

        selected_alert = matching_alerts[index]

        start = timezone.now()
        end = start + timezone.timedelta(days=selected_alert.cover_duration_days)

        policy = Policy.objects.create(
            user=user,
            risk_alert=selected_alert,
            premium_paid=selected_alert.premium_amount,
            start_date=start,
            end_date=end,
        )

        return (
            f"END You've purchased {selected_alert.cover_type} cover for "
            f"KES {selected_alert.premium_amount}.\n"
            f"Policy ref: {policy.reference_code}\n"
            f"Valid until {end.strftime('%d %b %Y')}."
        )

    return "END Something went wrong. Please try again."


def handle_check_policies(user):
    policies = user.policies.filter(status="Active")

    if not policies.exists():
        return "END You have no active policies."

    lines = "\n".join(
        f"{p.risk_alert.cover_type} - exp {p.end_date.strftime('%d %b')}"
        for p in policies
    )
    return f"END Your active policies:\n{lines}"

@csrf_exempt
def sms_callback(request):
    from_number = request.POST.get("from", "")
    text = request.POST.get("text", "")
    print(f"Incoming SMS from {from_number}: {text}")
    return HttpResponse(status=200)