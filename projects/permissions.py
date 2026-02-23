"""
Permission utilities for role-based access control in projects.
Implements hierarchical access rules based on office, department, and port location.
"""
from django.db.models import Q
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


class ProjectPermissions:
    """
    Centralized project access control logic.
    """
    
    @staticmethod
    def get_visible_projects(user):
        """
        Returns queryset of projects visible to the user based on their role.
        """
        from projects.models import Project
        
        if user.office == 'executive_director':
            # ED sees all projects
            return Project.objects.all()
        
        elif user.office == 'general_manager':
            # GM sees all projects from any department (division-wide)
            # Can also see projects they created
            return Project.objects.filter(
                Q(created_by__department__in=[d[0] for d in user.DEPARTMENT_CHOICES]) |
                Q(created_by=user) |
                Q(project_manager=user) |
                Q(supervisor=user)
            ).distinct()
        
        elif user.office == 'assistant_general_manager':
            # AGM sees projects from their department only
            return Project.objects.filter(
                Q(department=user.department) |
                Q(created_by=user) |
                Q(project_manager=user) |
                Q(supervisor=user)
            ).distinct()
        
        elif user.office == 'chief_port_engineer':
            # CPE sees projects from their division at their port location
            return Project.objects.filter(
                Q(location=user.port_location, department=user.department) |
                Q(created_by=user) |
                Q(project_manager=user) |
                Q(supervisor=user)
            ).distinct()
        
        elif user.office == 'unit_head':
            # UH sees projects from their department at their port location
            return Project.objects.filter(
                Q(location=user.port_location, department=user.department) |
                Q(created_by=user) |
                Q(project_manager=user) |
                Q(supervisor=user)
            ).distinct()
        
        else:  # engineer
            # Engineer sees only projects they created, manage, supervise, or are assigned to
            return Project.objects.filter(
                Q(created_by=user) |
                Q(project_manager=user) |
                Q(supervisor=user) |
                Q(stages__assigned_to=user)
            ).distinct()
    
    @staticmethod
    def can_approve_project(user, project):
        """Check if user can approve a project."""
        if user.office == 'executive_director':
            return True
        if user.office == 'general_manager':
            # GM can approve projects from their division
            return project.department in [d[0] for d in user.DEPARTMENT_CHOICES] or user == project.created_by
        if user.office == 'assistant_general_manager':
            # AGM can approve projects from their department
            return project.department == user.department
        return False
    
    @staticmethod
    def can_manage_users(user):
        """Check if user can manage user accounts."""
        return user.office in ['executive_director', 'general_manager', 
                              'assistant_general_manager', 'chief_port_engineer', 'unit_head']
    
    @staticmethod
    def get_visible_users(user):
        """Get queryset of users that the current user can manage."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        if user.office == 'executive_director':
            # ED can see all users
            return User.objects.all()
        
        elif user.office == 'general_manager':
            # GM can see users from their division
            return User.objects.filter(department=user.department)
        
        elif user.office == 'assistant_general_manager':
            # AGM can see users from their department
            return User.objects.filter(department=user.department)
        
        elif user.office == 'chief_port_engineer':
            # CPE can see users from their division at their port location
            return User.objects.filter(department=user.department, port_location=user.port_location)
        
        elif user.office == 'unit_head':
            # UH can see users from their department at their port location
            return User.objects.filter(department=user.department, port_location=user.port_location)
        
        else:  # engineer
            # Engineers cannot manage users
            return User.objects.none()
    
    @staticmethod
    def get_pending_approvals(user):
        """Get pending approvals/notifications for the user based on their role."""
        from projects.models import Project, ProjectNomination, Budget
        
        user_pending_projects = Project.objects.none()
        user_pending_nominations = ProjectNomination.objects.none()
        user_pending_budgets = Budget.objects.none()
        
        if user.office == 'executive_director':
            # ED sees all pending projects, nominations, and budgets
            user_pending_projects = Project.objects.filter(status__in=['submitted', 'under_review'])
            user_pending_nominations = ProjectNomination.objects.filter(status__in=['pending_gm', 'pending_ed'])
            user_pending_budgets = Budget.objects.filter(status='submitted')
        
        elif user.office == 'general_manager':
            # GM sees pending projects from their divisions, nominations, and budgets requiring their approval
            user_pending_projects = Project.objects.filter(
                status__in=['submitted', 'under_review'],
                department=user.department
            )
            user_pending_nominations = ProjectNomination.objects.filter(
                status='pending_gm',
                project__department=user.department
            )
            user_pending_budgets = Budget.objects.filter(
                status='submitted',
                department=user.department
            )
        
        elif user.office == 'assistant_general_manager':
            # AGM sees pending projects from their department, nominations, and budgets
            user_pending_projects = Project.objects.filter(
                status__in=['submitted', 'under_review'],
                department=user.department
            )
            user_pending_nominations = ProjectNomination.objects.filter(
                status='pending_gm',
                project__department=user.department
            )
            user_pending_budgets = Budget.objects.filter(
                status='submitted',
                department=user.department
            )
        
        elif user.office == 'chief_port_engineer':
            # CPE sees pending projects from their division at their port location
            user_pending_projects = Project.objects.filter(
                status__in=['submitted', 'under_review'],
                location=user.port_location,
                department=user.department
            )
        
        elif user.office == 'unit_head':
            # UH sees pending projects from their department at their port location
            user_pending_projects = Project.objects.filter(
                status__in=['submitted', 'under_review'],
                location=user.port_location,
                department=user.department
            )
        
        else:  # engineer
            # Engineer sees approvals they submitted (personal notifications)
            # Also stage approvals they're assigned to
            user_pending_projects = Project.objects.filter(
                Q(status__in=['submitted', 'under_review'], created_by=user) |
                Q(stages__assigned_to=user, stages__status__in=['requires_approval', 'pending'])
            ).distinct()
        
        return user_pending_projects, user_pending_nominations, user_pending_budgets


class ProjectAccessMixin:
    """Mixin for class-based views to enforce project access control."""
    
    def get_object(self, queryset=None):
        """Override to enforce access control."""
        obj = super().get_object(queryset)
        if not self.has_project_access(self.request.user, obj):
            messages.error(self.request, "You don't have permission to access this project.")
            raise PermissionError("Access denied")
        return obj
    
    @staticmethod
    def has_project_access(user, project):
        """Check if user has access to the project."""
        visible_projects = ProjectPermissions.get_visible_projects(user)
        return visible_projects.filter(project_id=project.project_id).exists()


def project_access_required(view_func):
    """Decorator to enforce project access control on function-based views."""
    @wraps(view_func)
    def wrapper(request, *args, project_id=None, **kwargs):
        if project_id:
            from projects.models import Project
            try:
                project = Project.objects.get(project_id=project_id)
                visible_projects = ProjectPermissions.get_visible_projects(request.user)
                if not visible_projects.filter(project_id=project_id).exists():
                    messages.error(request, "You don't have permission to access this project.")
                    return redirect('dashboard')
            except Project.DoesNotExist:
                messages.error(request, "Project not found.")
                return redirect('dashboard')
        return view_func(request, *args, project_id=project_id, **kwargs)
    return wrapper
