import random
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
import requests

from .models import OTPVerification


def generate_otp_code():
    return str(random.randint(1000, 9999))


def create_otp_for_phone(phone_number):
    """
    Inaunda OTP mpya, inaifuta zile za zamani zisizotumika kwa namba hiyo
    ili kuzuia mkanganyiko, na inaihifadhi yenye muda wa dakika 5.
    """
    OTPVerification.objects.filter(
        phone_number=phone_number, is_used=False
    ).update(is_used=True)  # zile za zamani zinazimwa

    code = generate_otp_code()
    expires_at = timezone.now() + timedelta(minutes=5)

    otp = OTPVerification.objects.create(
        phone_number=phone_number,
        code=code,
        expires_at=expires_at,
    )
    return otp


def verify_otp_code(phone_number, code):
    """
    Inarudisha (True, None) kama OTP ni sahihi na bado halali.
    Inarudisha (False, sababu) kama haifai.
    """
    try:
        otp = OTPVerification.objects.filter(
            phone_number=phone_number,
            code=code,
            is_used=False,
        ).latest('created_at')
    except OTPVerification.DoesNotExist:
        return False, "Msimbo si sahihi."

    if otp.expires_at < timezone.now():
        return False, "Msimbo umeisha muda wake. Omba mpya."

    otp.is_used = True
    otp.save(update_fields=['is_used'])
    return True, None


def send_sms(phone_number, message):
    """
    Inatuma SMS kupitia Africa's Talking.
    Kwenye DEBUG/sandbox mode, badala ya kutuma kweli, tunaprint
    kwenye console ili uweze kuendelea kujenga bila akaunti halisi.
    """
    if settings.DEBUG:
        print(f"\n========== [SANDBOX SMS] ==========")
        print(f"KWENDA: {phone_number}")
        print(f"UJUMBE: {message}")
        print(f"=====================================\n")
        return True

    try:
        url = "https://api.africastalking.com/version1/messaging"
        headers = {
            "apiKey": settings.AFRICASTALKING_API_KEY,
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }
        data = {
            "username": settings.AFRICASTALKING_USERNAME,
            "to": phone_number,
            "message": message,
            "from": settings.SENDER_ID,
        }
        response = requests.post(url, headers=headers, data=data, timeout=10)
        return response.status_code == 201 or response.status_code == 200
    except requests.RequestException:
        return False