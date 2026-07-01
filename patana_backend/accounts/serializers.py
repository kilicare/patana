from rest_framework import serializers
from .models import (
    User, CustomerProfile, LandlordProfile,
    TechnicianProfile, GigWorkerProfile, DeviceSession,
)


class RegisterRequestSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=20)

    def validate_phone_number(self, value):
        value = value.strip().replace(' ', '')
        if not value.startswith('+'):
            raise serializers.ValidationError(
                "Namba ya simu lazima ianze na '+' (mfano +255712345678)."
            )
        if len(value) < 10:
            raise serializers.ValidationError("Namba ya simu si sahihi.")
        return value


class VerifyOTPSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=20)
    code = serializers.CharField(max_length=6)


class CompleteProfileSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=20)
    full_name = serializers.CharField(max_length=255)
    region = serializers.CharField(max_length=100, required=False, allow_blank=True)
    district = serializers.CharField(max_length=100, required=False, allow_blank=True)
    latitude = serializers.FloatField(required=False, allow_null=True)
    longitude = serializers.FloatField(required=False, allow_null=True)
    preferred_language = serializers.ChoiceField(
        choices=['sw', 'en'], default='sw'
    )


class LoginRequestSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=20)


class SwitchRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(
        choices=['customer', 'landlord', 'technician', 'gigworker', 'admin']
    )


class AddRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(
        choices=['customer', 'landlord', 'technician', 'gigworker']
    )
    full_name = serializers.CharField(max_length=255)


class DeviceSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceSession
        fields = ['id', 'device_fingerprint', 'ip_address', 'location_approx',
                  'created_at', 'last_used_at']


class MeResponseSerializer(serializers.ModelSerializer):
    verified_roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'phone_number', 'email', 'preferred_language',
                  'date_joined', 'verified_roles']

    def get_verified_roles(self, obj):
        from .tokens import get_verified_roles
        return get_verified_roles(obj)