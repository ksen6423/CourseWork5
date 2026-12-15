from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOwnerOrReadOnly(BasePermission):
    """Публичные привычки читают все, редактирует только владелец."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return obj.is_published or obj.user == request.user
        return obj.user == request.user
