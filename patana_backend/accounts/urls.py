from django.urls import path
from .views import (
    RegisterRequestView, LoginRequestView, VerifyOTPView,
    CompleteProfileView, RefreshTokenView, LogoutView,
    SwitchRoleView, AddRoleView, MeView,
    DeviceListView, DeviceDeleteView,
)

urlpatterns = [
    path('register/', RegisterRequestView.as_view(), name='auth-register'),
    path('login-request/', LoginRequestView.as_view(), name='auth-login-request'),
    path('verify-otp/', VerifyOTPView.as_view(), name='auth-verify-otp'),
    path('complete-profile/', CompleteProfileView.as_view(), name='auth-complete-profile'),
    path('refresh/', RefreshTokenView.as_view(), name='auth-refresh'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('switch-role/', SwitchRoleView.as_view(), name='auth-switch-role'),
    path('add-role/', AddRoleView.as_view(), name='auth-add-role'),
    path('me/', MeView.as_view(), name='auth-me'),
    path('devices/', DeviceListView.as_view(), name='auth-devices'),
    path('devices/<int:device_id>/', DeviceDeleteView.as_view(), name='auth-device-delete'),
]