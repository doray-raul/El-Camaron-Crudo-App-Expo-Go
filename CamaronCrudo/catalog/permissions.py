"""Custom permission rules: who can read and who can change each resource."""

from rest_framework import permissions


class IsAdminOrReadOnly(permissions.BasePermission):
    """Anyone can see the menu and the store; only the admin can change them."""

    def has_permission(self, request, view):
        """GET / HEAD / OPTIONS are allowed for everyone; any change needs is_staff."""
        return request.method in permissions.SAFE_METHODS or bool(request.user and request.user.is_staff)


def is_admin(request):
    """True when the request comes from a business administrator (is_staff)."""
    user = getattr(request, 'user', None)
    return bool(user and user.is_authenticated and user.is_staff)


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Only the author (or an admin) can edit or delete."""

    def has_object_permission(self, request, view, obj):
        """Reading is free; editing or deleting needs to be the author or an admin."""
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user == request.user or request.user.is_staff
