from rest_framework_simplejwt.tokens import RefreshToken


def get_verified_roles(user):
    """
    Inaangalia ni roles zipi user huyu anazo (kupitia OneToOne profiles
    zilizopo), kwa kila role ikionyesha kama ni 'verified' au la.
    Customer haitaji verification - ikiwepo profile, ni verified.
    """
    roles = {}

    if hasattr(user, 'customer_profile'):
        roles['customer'] = 'verified'

    if hasattr(user, 'landlord_profile'):
        roles['landlord'] = user.landlord_profile.verification_status

    if hasattr(user, 'technician_profile'):
        roles['technician'] = user.technician_profile.verification_status

    if hasattr(user, 'gigworker_profile'):
        roles['gigworker'] = user.gigworker_profile.verification_status

    if user.is_staff:
        roles['admin'] = 'verified'

    return roles


def generate_tokens_for_user(user, active_role=None):
    """
    Inaunda Access + Refresh token zenye custom claims:
    user_id, active_role, verified_roles, is_staff.
    Kama active_role haijatolewa, mfumo unachagua role ya kwanza
    iliyopo, vinginevyo 'none' (mtumiaji bado hajachagua role yoyote).
    """
    refresh = RefreshToken.for_user(user)

    verified_roles = get_verified_roles(user)

    if active_role is None:
        active_role = next(iter(verified_roles.keys()), 'none')

    refresh['phone_number'] = user.phone_number
    refresh['active_role'] = active_role
    refresh['verified_roles'] = verified_roles
    refresh['is_staff'] = user.is_staff

    access = refresh.access_token
    access['phone_number'] = user.phone_number
    access['active_role'] = active_role
    access['verified_roles'] = verified_roles
    access['is_staff'] = user.is_staff

    return {
        'access': str(access),
        'refresh': str(refresh),
        'active_role': active_role,
        'verified_roles': verified_roles,
    }