from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from datetime import datetime
import json

User = get_user_model()

@login_required
def dashboard(request):
    user = request.user
    
    # Import Project model here to avoid circular imports
    from projects.models import Project
    from projects.permissions import ProjectPermissions
    from django.db.models import Q
    
    # Get user-visible projects using permission system
    projects = ProjectPermissions.get_visible_projects(user)
    
    # Handle search functionality
    search_query = request.GET.get('search', '').strip()
    if search_query:
        projects = projects.filter(
            Q(project_id__icontains=search_query) |
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(location__icontains=search_query) |
            Q(contractor__name__icontains=search_query) |
            Q(contractor__registration_number__icontains=search_query)
        ).distinct()
    
    # Statistics
    total_projects = projects.count()
    active_projects = projects.filter(status='in_progress').count()
    
    # Calculate overdue projects
    overdue_projects = 0
    for project in projects.filter(status='in_progress'):
        if project.approved_end_date and project.approved_end_date < datetime.now().date():
            overdue_projects += 1
    
    # Get pending approvals using permission system
    pending_projects_qs, pending_nominations_qs, pending_budgets_qs = ProjectPermissions.get_pending_approvals(user)
    pending_approvals = pending_projects_qs.count() + pending_nominations_qs.count() + pending_budgets_qs.count()
    
    # Recent projects - include all when searching, otherwise just 5
    if search_query:
        recent_projects = list(projects.order_by('-created_at')[:20])
    else:
        recent_projects = list(projects.order_by('-created_at')[:5])
    
    # Budget statistics (simplified)
    total_budget = sum([p.estimated_budget for p in projects])
    spent_budget = sum([p.spent_budget for p in projects])
    
    context = {
        'user': user,
        'total_projects': total_projects,
        'active_projects': active_projects,
        'overdue_projects': overdue_projects,
        'pending_approvals': pending_approvals,
        'recent_projects': recent_projects,
        'pending_projects': pending_projects_qs,
        'pending_nominations': pending_nominations_qs,
        'pending_budgets': pending_budgets_qs,
        'total_budget': total_budget,
        'spent_budget': spent_budget,
        'page_title': 'Dashboard',
    }
    
    return render(request, 'dashboard/index.html', context)

@login_required
def analytics_view(request):
    # Only management can view analytics
    if not request.user.office in ['executive_director', 'general_manager', 'assistant_general_manager']:
        return redirect('dashboard')
    
    # Import Project model here
    from projects.models import Project
    
    # Get all projects for analytics
    projects = Project.objects.all()
    
    # Status distribution
    status_counts = {}
    for project in projects:
        status = project.get_status_display()
        status_counts[status] = status_counts.get(status, 0) + 1
    
    context = {
        'status_counts': json.dumps(status_counts),
        'total_projects': projects.count(),
        'page_title': 'Analytics',
    }
    
    return render(request, 'dashboard/analytics.html', context)