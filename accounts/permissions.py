from rest_framework.permissions import BasePermission

ROLE_ACCESS = {
    "SUPER ADMIN": {"products", "orders", "inventory", "customers", "returns", "analytics", "coupons"},
    "PRODUCT MANAGER": {"products", "coupons"},
    "ORDER MANAGER": {"orders", "returns"},
    "INVENTORY MANAGER": {"inventory", "products_read"},
    "CUSTOMER SUPPORT": {"customers", "orders_read", "returns"},
}


def user_roles(user):
    if not user.is_authenticated:
        return set()
    names = set(user.groups.values_list("name", flat=True))
    if user.is_superuser:
        names.add("SUPER ADMIN")
    return names


def has_area(user, area):
    for r in user_roles(user):
        if area in ROLE_ACCESS.get(r, set()):
            return True
    return False


def AreaPermission(area, read_area=None):
    """Staff-only permission: role must grant `area` (or `read_area` for safe methods)."""
    class _P(BasePermission):
        def has_permission(self, request, view):
            u = request.user
            if not (u and u.is_authenticated and u.is_staff and u.is_active):
                return False
            if has_area(u, area):
                return True
            return request.method in ("GET", "HEAD", "OPTIONS") and bool(read_area) and has_area(u, read_area)
    return _P
