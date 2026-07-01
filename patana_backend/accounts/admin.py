from django.contrib import admin
from .models import (
    User, OTPVerification, DeviceSession, CustomerProfile,
    LandlordProfile, TechnicianProfile, GigWorkerProfile,
    ServiceCategory, GigCategory,
)

admin.site.register(User)
admin.site.register(OTPVerification)
admin.site.register(DeviceSession)
admin.site.register(CustomerProfile)
admin.site.register(LandlordProfile)
admin.site.register(TechnicianProfile)
admin.site.register(GigWorkerProfile)
admin.site.register(ServiceCategory)
admin.site.register(GigCategory)