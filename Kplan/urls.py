"""
URL configuration for Kplan project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# Kplan/urls.py
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from accounts.views import signup
from accounts.views import signup, manager_dashboard, employe_detail, projet_create, projet_detail, projets_list, employee_home, employee_project_board, employee_update_task_status, manager_employee_board

def home(request):
    return HttpResponse(f"Bonjour {request.user.email} — connecté={request.user.is_authenticated}")

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/',  auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('signup/', signup, name='signup'),
    path('home/', login_required(home), name='home'),   # <- page après login
    path('', auth_views.LoginView.as_view(template_name='registration/login.html')),
]

from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from accounts.views import signup, manager_dashboard, employe_detail

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path('login/',  auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('signup/', signup, name='signup'),

    # Dashboard manager
    path('manager/', manager_dashboard, name='manager_dashboard'),
    path('manager/employe/<int:user_id>/', employe_detail, name='manager_employe_detail'),

    # accueil simple (login si non connecté)
    path('', auth_views.LoginView.as_view(template_name='registration/login.html')),
    
    # Projets
    path('manager/projets/nouveau/', projet_create, name='projet_create'),
    path('manager/projets/', projets_list, name='projets_list'),
    path('manager/projets/<int:projet_id>/', projet_detail, name='projet_detail'),


    path('', auth_views.LoginView.as_view(template_name='registration/login.html')),

]

urlpatterns += [
    path('mes-projets/', employee_home, name='employee_home'),
    path('mes-projets/<int:projet_id>/', employee_project_board, name='employee_project_board'),
    path('mes-projets/<int:projet_id>/update/', employee_update_task_status, name='employee_update_task_status'),
]

# Kplan/urls.py
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required

@login_required
def after_login(request):
    if getattr(request.user, 'role', None) == 'manager':
        return redirect('manager_dashboard')
    return redirect('employee_home')

urlpatterns += [
    path('after-login/', after_login, name='after_login'),
]

urlpatterns += [
    path(
        'manager/projets/<int:projet_id>/employe/<int:user_id>/kanban/',
        manager_employee_board,
        name='manager_employee_board',
    ),
]