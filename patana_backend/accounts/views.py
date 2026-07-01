from django.contrib.gis.geos import Point
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .models import (
    User, CustomerProfile, LandlordProfile,
    TechnicianProfile, GigWorkerProfile, DeviceSession,
)
from .serializers import (
    RegisterRequestSerializer, VerifyOTPSerializer,
    CompleteProfileSerializer, LoginRequestSerializer,
    SwitchRoleSerializer, AddRoleSerializer,
    DeviceSessionSerializer, MeResponseSerializer,
)
from .utils import create_otp_for_phone, verify_otp_code, send_sms
from .tokens import generate_tokens_for_user, get_verified_roles


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')


def record_device_session(user, request):
    fingerprint = request.META.get('HTTP_USER_AGENT', 'unknown-device')[:255]
    DeviceSession.objects.create(
        user=user,
        device_fingerprint=fingerprint,
        ip_address=get_client_ip(request),
    )


class RegisterRequestView(APIView):
    """
    POST /api/auth/register/
    Hatua ya kwanza: mtumiaji anaweka namba ya simu pekee.
    Mfumo unatuma OTP. Haitengenezi User bado - User inatengenezwa
    baada ya OTP kuthibitishwa (VerifyOTPView).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone_number = serializer.validated_data['phone_number']

        otp = create_otp_for_phone(phone_number)
        send_sms(
            phone_number,
            f"Msimbo wako wa PATANA ni: {otp.code}. Usimwambie mtu yeyote."
        )

        return Response({
            "message": "Msimbo umetumwa kwa SMS.",
            "phone_number": phone_number,
        }, status=status.HTTP_200_OK)


class LoginRequestView(APIView):
    """
    POST /api/auth/login-request/
    Kwa mtumiaji aliyeshajisajili - anaomba OTP mpya ya kuingia.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone_number = serializer.validated_data['phone_number']

        if not User.objects.filter(phone_number=phone_number).exists():
            return Response(
                {"error": "Hakuna akaunti yenye namba hii. Jiunge kwanza."},
                status=status.HTTP_404_NOT_FOUND
            )

        otp = create_otp_for_phone(phone_number)
        send_sms(
            phone_number,
            f"Msimbo wako wa PATANA ni: {otp.code}."
        )

        return Response({
            "message": "Msimbo umetumwa kwa SMS.",
            "phone_number": phone_number,
        }, status=status.HTTP_200_OK)


class VerifyOTPView(APIView):
    """
    POST /api/auth/verify-otp/
    Inathibitisha OTP. Kama User bado hayupo (registration ya kwanza),
    inamtengeneza kwa namba ya simu pekee (bila profile bado) na
    kurudisha flag 'profile_required': True ili frontend ielekeze
    kwenye CompleteProfileView.
    Kama User tayari yupo, inarudisha tokens moja kwa moja (login).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone_number = serializer.validated_data['phone_number']
        code = serializer.validated_data['code']

        is_valid, error_message = verify_otp_code(phone_number, code)
        if not is_valid:
            return Response({"error": error_message}, status=status.HTTP_400_BAD_REQUEST)

        user, created = User.objects.get_or_create(
            phone_number=phone_number,
            defaults={'is_active': True}
        )

        record_device_session(user, request)

        verified_roles = get_verified_roles(user)
        profile_required = len(verified_roles) == 0

        if profile_required:
            return Response({
                "message": "OTP imethibitishwa. Kamilisha profile yako.",
                "profile_required": True,
                "phone_number": phone_number,
            }, status=status.HTTP_200_OK)

        tokens = generate_tokens_for_user(user)
        return Response({
            "message": "Umeingia kikamilifu.",
            "profile_required": False,
            **tokens,
        }, status=status.HTTP_200_OK)


class CompleteProfileView(APIView):
    """
    POST /api/auth/complete-profile/
    Inakamilisha onboarding ya mtumiaji mpya: jina, eneo, lugha,
    na inamfanya kuwa CustomerProfile kwa default (kila mtu anaanza
    kama Customer - roles nyingine zinaongezwa baadaye kwa hiari
    kupitia AddRoleView).
    Hii inafanyika MARA MOJA tu, mara baada ya OTP ya kwanza.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CompleteProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            user = User.objects.get(phone_number=data['phone_number'])
        except User.DoesNotExist:
            return Response(
                {"error": "Tafadhali jiandikishe kwanza na uthibitishe OTP."},
                status=status.HTTP_404_NOT_FOUND
            )

        if hasattr(user, 'customer_profile'):
            return Response(
                {"error": "Profile yako tayari imekamilika."},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.preferred_language = data.get('preferred_language', 'sw')
        user.save(update_fields=['preferred_language'])

        location_point = None
        lat = data.get('latitude')
        lng = data.get('longitude')
        if lat is not None and lng is not None:
            location_point = Point(lng, lat, srid=4326)

        CustomerProfile.objects.create(
            user=user,
            full_name=data['full_name'],
            region=data.get('region', ''),
            district=data.get('district', ''),
            location_point=location_point,
        )

        record_device_session(user, request)

        tokens = generate_tokens_for_user(user, active_role='customer')
        return Response({
            "message": "Karibu PATANA! Account yako iko tayari.",
            **tokens,
        }, status=status.HTTP_201_CREATED)


class RefreshTokenView(APIView):
    """
    POST /api/auth/refresh/
    SimpleJWT inashughulikia rotation na blacklist kiotomatiki
    (kwa sababu ROTATE_REFRESH_TOKENS=True na
    BLACKLIST_AFTER_ROTATION=True kwenye settings).
    Tunaandika view yetu wenyewe ili turudishe active_role na
    verified_roles zilizosasishwa (kwa mfano, kama Admin ame-verify
    role mpya tangu mara ya mwisho alivyoingia).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {"error": "Refresh token inahitajika."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            old_refresh = RefreshToken(refresh_token)
        except TokenError:
            return Response(
                {"error": "Refresh token si sahihi au imeisha muda wake. Ingia tena."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        user_id = old_refresh.payload.get('user_id')
        active_role = old_refresh.payload.get('active_role', 'customer')

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {"error": "Mtumiaji hapatikani."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Blacklist ya token ya zamani (rotation + reuse detection)
        try:
            old_refresh.blacklist()
        except AttributeError:
            pass  # blacklist app haijawekwa - haitafika hapa kwa sababu tumeiweka

        tokens = generate_tokens_for_user(user, active_role=active_role)
        return Response(tokens, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """
    POST /api/auth/logout/
    Inaweka refresh token kwenye blacklist - haitaweza kutumika tena.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {"error": "Refresh token inahitajika."},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return Response(
                {"error": "Token si sahihi."},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({"message": "Umetoka kikamilifu."}, status=status.HTTP_200_OK)


class SwitchRoleView(APIView):
    """
    POST /api/auth/switch-role/
    Inabadilisha active_role bila logout - inarudisha tokens mpya
    zenye active_role iliyobadilishwa. Inakataa kubadilisha kwenda
    role ambayo mtumiaji hana profile yake bado.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SwitchRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        requested_role = serializer.validated_data['role']

        user = request.user
        verified_roles = get_verified_roles(user)

        if requested_role not in verified_roles:
            return Response(
                {"error": f"Huna profile ya '{requested_role}'. Iongeze kwanza."},
                status=status.HTTP_400_BAD_REQUEST
            )

        tokens = generate_tokens_for_user(user, active_role=requested_role)
        return Response(tokens, status=status.HTTP_200_OK)


class AddRoleView(APIView):
    """
    POST /api/auth/add-role/
    Inamruhusu mtumiaji aliyeshaingia (km kama Customer) kuongeza
    role mpya (landlord/technician/gigworker) bila kutengeneza
    account mpya. Profile mpya inaanza ikiwa 'pending' kama
    inahitaji verification (landlord/technician/gigworker).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AddRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = serializer.validated_data['role']
        full_name = serializer.validated_data['full_name']
        user = request.user

        if role == 'customer':
            if hasattr(user, 'customer_profile'):
                return Response(
                    {"error": "Tayari una profile ya Customer."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            CustomerProfile.objects.create(user=user, full_name=full_name)

        elif role == 'landlord':
            if hasattr(user, 'landlord_profile'):
                return Response(
                    {"error": "Tayari una profile ya Landlord."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            LandlordProfile.objects.create(user=user, full_name=full_name)

        elif role == 'technician':
            if hasattr(user, 'technician_profile'):
                return Response(
                    {"error": "Tayari una profile ya Technician."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            TechnicianProfile.objects.create(user=user, full_name=full_name)

        elif role == 'gigworker':
            if hasattr(user, 'gigworker_profile'):
                return Response(
                    {"error": "Tayari una profile ya Gig Worker."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            GigWorkerProfile.objects.create(user=user, full_name=full_name)

        tokens = generate_tokens_for_user(user, active_role=role)
        return Response({
            "message": f"Profile ya {role} imeongezwa. Inasubiri uthibitisho ikiwa inahitajika.",
            **tokens,
        }, status=status.HTTP_201_CREATED)


class MeView(APIView):
    """
    GET /api/auth/me/
    Taarifa za mtumiaji aliyeingia kwa sasa.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = MeResponseSerializer(request.user)
        data = serializer.data
        data['active_role'] = request.auth.get('active_role') if request.auth else None
        return Response(data, status=status.HTTP_200_OK)


class DeviceListView(APIView):
    """
    GET /api/auth/devices/
    Anaona vifaa vyote vilivyowahi kuingia kwenye akaunti yake.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        devices = DeviceSession.objects.filter(user=request.user).order_by('-last_used_at')
        serializer = DeviceSessionSerializer(devices, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class DeviceDeleteView(APIView):
    """
    DELETE /api/auth/devices/<id>/
    Anafuta kifaa fulani (km ameuza simu ya zamani).
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, device_id):
        try:
            device = DeviceSession.objects.get(id=device_id, user=request.user)
        except DeviceSession.DoesNotExist:
            return Response(
                {"error": "Kifaa hakipatikani."},
                status=status.HTTP_404_NOT_FOUND
            )
        device.delete()
        return Response(
            {"message": "Kifaa kimefutwa."},
            status=status.HTTP_204_NO_CONTENT
        )