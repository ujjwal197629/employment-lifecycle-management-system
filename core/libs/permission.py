from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):

    def has_permission(self, request, view):

        return request.user.is_authenticated and request.user.user_type == "Admin"
    
class IsAdminOrRecruiter(BasePermission):
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and 
            (request.user.user_type == "Admin" or request.user.user_type == "Recruiter")
        )