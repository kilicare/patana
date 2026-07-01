import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.gis.db import models as gis_models
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError('Namba ya simu inahitajika')
        user = self.model(phone_number=phone_number, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(phone_number, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    LANGUAGE_CHOICES = (
        ('sw', 'Kiswahili'),
        ('en', 'English'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_number = models.CharField(max_length=20, unique=True)
    email = models.EmailField(null=True, blank=True)
    preferred_language = models.CharField(
        max_length=2, choices=LANGUAGE_CHOICES, default='sw'
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'phone_number'
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.phone_number


class OTPVerification(models.Model):
    phone_number = models.CharField(max_length=20)
    code = models.CharField(max_length=6)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def __str__(self):
        return f"{self.phone_number} - {self.code}"


class DeviceSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='devices')
    device_fingerprint = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    location_approx = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.phone_number} - {self.device_fingerprint[:10]}"


class CustomerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    full_name = models.CharField(max_length=255)
    profile_picture_url = models.URLField(null=True, blank=True)
    region = models.CharField(max_length=100, null=True, blank=True)
    district = models.CharField(max_length=100, null=True, blank=True)
    location_point = gis_models.PointField(null=True, blank=True, srid=4326)
    tenant_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    employer_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name


class LandlordProfile(models.Model):
    VERIFICATION_STATUS = (
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    )
    SUBSCRIPTION_TIER = (
        ('free', 'Free'),
        ('pro', 'Pro'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='landlord_profile')
    full_name = models.CharField(max_length=255)
    profile_picture_url = models.URLField(null=True, blank=True)
    nida_document_url = models.URLField(null=True, blank=True)
    selfie_url = models.URLField(null=True, blank=True)
    verification_status = models.CharField(
        max_length=20, choices=VERIFICATION_STATUS, default='pending'
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='verified_landlords'
    )
    subscription_tier = models.CharField(
        max_length=10, choices=SUBSCRIPTION_TIER, default='free'
    )
    subscription_expires_at = models.DateTimeField(null=True, blank=True)
    viewing_requests_this_month = models.PositiveIntegerField(default=0)
    landlord_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name


class ServiceCategory(models.Model):
    name_sw = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100)
    icon = models.CharField(max_length=10, default='🔧')

    def __str__(self):
        return self.name_sw


class TechnicianProfile(models.Model):
    VERIFICATION_STATUS = (
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='technician_profile')
    full_name = models.CharField(max_length=255)
    profile_picture_url = models.URLField(null=True, blank=True)
    bio = models.TextField(null=True, blank=True)
    categories = models.ManyToManyField(ServiceCategory, related_name='technicians')

    service_area_point = gis_models.PointField(null=True, blank=True, srid=4326)
    service_radius_km = models.PositiveIntegerField(default=10)

    base_price_min = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    base_price_max = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    nida_document_url = models.URLField(null=True, blank=True)
    selfie_url = models.URLField(null=True, blank=True)
    verification_status = models.CharField(
        max_length=20, choices=VERIFICATION_STATUS, default='pending'
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='verified_technicians'
    )

    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    total_jobs_completed = models.PositiveIntegerField(default=0)
    trust_score = models.PositiveIntegerField(default=50)
    is_available = models.BooleanField(default=True)

    free_unlocks_remaining_this_month = models.PositiveIntegerField(default=5)
    bundle_credits_remaining = models.PositiveIntegerField(default=0)

    last_active_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name


class GigCategory(models.Model):
    name_sw = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100)
    icon = models.CharField(max_length=10, default='👷')

    def __str__(self):
        return self.name_sw


class GigWorkerProfile(models.Model):
    VERIFICATION_STATUS = (
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    )
    BADGE_LEVELS = (
        ('new', 'Mfanyakazi Mpya'),
        ('trusted', 'Mfanyakazi wa Kuamini'),
        ('excellent', 'Mfanyakazi Bora'),
        ('star', 'PATANA Star Worker'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='gigworker_profile')
    full_name = models.CharField(max_length=255)
    profile_picture_url = models.URLField(null=True, blank=True)
    bio = models.TextField(null=True, blank=True)
    skill_categories = models.ManyToManyField(GigCategory, related_name='workers')

    location_point = gis_models.PointField(null=True, blank=True, srid=4326)

    nida_document_url = models.URLField(null=True, blank=True)
    selfie_url = models.URLField(null=True, blank=True)
    verification_status = models.CharField(
        max_length=20, choices=VERIFICATION_STATUS, default='pending'
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='verified_gigworkers'
    )

    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    total_jobs_completed = models.PositiveIntegerField(default=0)
    trust_score = models.PositiveIntegerField(default=50)
    badge_level = models.CharField(max_length=20, choices=BADGE_LEVELS, default='new')
    is_available = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name