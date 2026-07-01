from rest_framework.permissions import BasePermission


class HasActiveRole(BasePermission):
    """
    Inathibitisha kwamba active_role iliyo ndani ya JWT token
    inalingana na role inayotakiwa kwa endpoint hiyo.
    Tumia kama: permission_classes = [HasActiveRole]
    na ongeza `required_role = 'technician'` kwenye View husika.
    """

    def has_permission(self, request, view):
        required_role = getattr(view, 'required_role', None)
        if required_role is None:
            return True

        token_payload = getattr(request, 'auth', None)
        if token_payload is None:
            return False

        active_role = token_payload.get('active_role')
        return active_role == required_role


class IsVerifiedForActiveRole(BasePermission):
    """
    Inahakikisha kwamba role iliyo active sasa hivi ina
    verification_status == 'verified' (muhimu kwa Technician/
    Landlord/GigWorker kufanya vitendo vinavyohitaji uthibitisho,
    km kuchapisha listing au kutuma quote).
    """

    def has_permission(self, request, view):
        token_payload = getattr(request, 'auth', None)
        if token_payload is None:
            return False

        active_role = token_payload.get('active_role')
        verified_roles = token_payload.get('verified_roles', {})

        if active_role in ('customer', 'admin'):
            return True

        return verified_roles.get(active_role) == 'verified'