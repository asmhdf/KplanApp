from django.shortcuts import render, redirect
from django.contrib.auth import login
from .forms import SignupForm

def signup(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            # (option) connecter directement
            # login(request, user)
            return redirect('login')
    else:
        form = SignupForm()
    return render(request, 'registration/signup.html', {'form': form})


from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.apps import apps
from .forms import EmployeUpdateForm

Utilisateur = apps.get_model('accounts', 'Utilisateur')

def is_manager(user):
    return getattr(user, 'role', None) == 'manager'

@login_required
@user_passes_test(is_manager)
def manager_dashboard(request):
    # Liste de tous les employés
    employes = Utilisateur.objects.filter(role='employe').order_by('nom')
    return render(request, 'manager/dashboard.html', {'employes': employes})

@login_required
@user_passes_test(is_manager)
def employe_detail(request, user_id: int):
    employe = get_object_or_404(Utilisateur, pk=user_id, role='employe')

    if request.method == 'POST':
        form = EmployeUpdateForm(request.POST, instance=employe)
        if form.is_valid():
            form.save()
            messages.success(request, f"Profil de {employe.nom} mis à jour.")
            return redirect('manager_employe_detail', user_id=employe.id)
        else:
            messages.error(request, "Veuillez corriger les erreurs.")
    else:
        form = EmployeUpdateForm(instance=employe)

    return render(request, 'manager/employe_detail.html', {
        'employe': employe,
        'form': form,
    })

from django.db import connection
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.apps import apps

from .forms import ProjetCreateForm, EmployeUpdateForm  # EmployeUpdateForm ajouté précédemment

Utilisateur = apps.get_model('accounts', 'Utilisateur')
Projet = apps.get_model('accounts', 'Projet')

def is_manager(user):
    return getattr(user, 'role', None) == 'manager'

@login_required
@user_passes_test(is_manager)
def projet_create(request):
    if request.method == 'POST':
        form = ProjetCreateForm(request.POST)
        if form.is_valid():
            # 1) créer le projet
            projet = Projet(nom=form.cleaned_data['nom'], id_manager=request.user)
            projet.save()  # insert dans table projet

            # 2) ajouter les membres sélectionnés dans projet_membre (SQL brut, robuste pour PK composite)
            membres = form.cleaned_data['membres']
            if membres:
                with connection.cursor() as c:
                    # MySQL : INSERT IGNORE évite l'erreur si déjà présent (PK composite)
                    c.executemany(
                        "INSERT IGNORE INTO projet_membre (id_projet, id_utilisateur) VALUES (%s, %s)",
                        [(projet.id, m.id) for m in membres]
                    )

            messages.success(request, f"Projet « {projet.nom} » créé avec succès.")
            return redirect('manager_dashboard')
        else:
            messages.error(request, "Veuillez corriger les erreurs.")
    else:
        form = ProjetCreateForm()

    return render(request, 'manager/projet_create.html', {'form': form})


from django.db import connection, transaction
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.apps import apps

from .forms import AssignTaskForm, ProjetCreateForm, EmployeUpdateForm

Utilisateur = apps.get_model('accounts', 'Utilisateur')
Projet = apps.get_model('accounts', 'Projet')
ProjetMembre = apps.get_model('accounts', 'ProjetMembre')
Tache = apps.get_model('accounts', 'Tache')

def is_manager(user):
    return getattr(user, 'role', None) == 'manager'

@login_required
@user_passes_test(is_manager)
def projets_list(request):
    projets = Projet.objects.filter(id_manager=request.user).order_by('nom')
    return render(request, 'manager/projets_list.html', {'projets': projets})

@login_required
@user_passes_test(is_manager)
def projet_detail(request, projet_id: int):
    projet = get_object_or_404(Projet, pk=projet_id, id_manager=request.user)

    membres_ids = list(ProjetMembre.objects.filter(id_projet=projet.id)
                       .values_list('id_utilisateur', flat=True))
    membres = Utilisateur.objects.filter(id__in=membres_ids).order_by('nom')

    if request.method == 'POST':
        form = AssignTaskForm(request.POST)
        if form.is_valid():
            user_id = form.cleaned_data['user_id']
            titre = form.cleaned_data['titre']
            description = form.cleaned_data['description']

            employe = get_object_or_404(Utilisateur, pk=user_id)
            with transaction.atomic():
                t = Tache(titre=titre, description=description, id_projet=projet)
                t.save()
                with connection.cursor() as c:
                    c.execute(
                        "INSERT IGNORE INTO tache_assignation (id_tache, id_utilisateur, statut) VALUES (%s, %s, %s)",
                        [t.id, employe.id, 'a_faire']
                    )
            messages.success(request, f"Tâche « {titre} » assignée à {employe.nom}.")
            return redirect('projet_detail', projet_id=projet.id)
        else:
            messages.error(request, "Veuillez corriger les erreurs du formulaire.")

    # >>> ICI : on passe une liste de (membre, form) plutôt qu'un dict
    pairs = [(m, AssignTaskForm(initial={'user_id': m.id})) for m in membres]

    return render(request, 'manager/projet_detail.html', {
        'projet': projet,
        'pairs': pairs,
    })

from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponseForbidden
from django.middleware.csrf import get_token

Utilisateur = apps.get_model('accounts', 'Utilisateur')
Projet = apps.get_model('accounts', 'Projet')
ProjetMembre = apps.get_model('accounts', 'ProjetMembre')
Tache = apps.get_model('accounts', 'Tache')
TacheAssignation = apps.get_model('accounts', 'TacheAssignation')

STATUTS = {'a_faire', 'en_cours', 'en_pause', 'bloque', 'termine'}

@login_required
def employee_home(request):
    """Liste des projets dont l'utilisateur courant est membre."""
    # ids de projets depuis la table de jointure
    p_ids = ProjetMembre.objects.filter(id_utilisateur=request.user.id).values_list('id_projet', flat=True)
    projets = Projet.objects.filter(id__in=p_ids).order_by('nom')
    return render(request, 'employee/home.html', {'projets': projets})

@login_required
def employee_project_board(request, projet_id: int):
    """Tableau Kanban des tâches assignées à l'utilisateur pour ce projet."""
    # Vérifie que l'employé appartient bien au projet
    is_member = ProjetMembre.objects.filter(id_projet=projet_id, id_utilisateur=request.user.id).exists()
    if not is_member:
        return HttpResponseForbidden("Accès refusé")

    projet = get_object_or_404(Projet, pk=projet_id)

    # Récupère TOUTES les tâches du projet assignées à l'utilisateur (via table d'assignation)
    # et les regroupe par statut
    assignations = (TacheAssignation.objects
                    .select_related('id_tache')
                    .filter(id_utilisateur=request.user.id, id_tache__id_projet=projet_id))

    par_statut = {s: [] for s in ['a_faire', 'en_cours', 'en_pause', 'bloque', 'termine']}
    for a in assignations:
        par_statut.setdefault(a.statut, []).append(a.id_tache)

    # CSRF pour fetch()
    csrf_token = get_token(request)
    return render(request, 'employee/kanban.html', {
        'projet': projet,
        'par_statut': par_statut,
        'csrf_token': csrf_token,
    })

@login_required
@require_POST
def employee_update_task_status(request, projet_id: int):
    """Reçoit {task_id, new_status} et met à jour tache_assignation.statut pour l'utilisateur courant."""
    # sécurité : l'utilisateur doit appartenir au projet
    is_member = ProjetMembre.objects.filter(id_projet=projet_id, id_utilisateur=request.user.id).exists()
    if not is_member:
        return JsonResponse({'ok': False, 'error': 'forbidden'}, status=403)

    task_id = request.POST.get('task_id')
    new_status = request.POST.get('new_status')

    if not task_id or new_status not in STATUTS:
        return JsonResponse({'ok': False, 'error': 'bad_request'}, status=400)

    # Vérifie que la tâche appartient bien au projet et est assignée à cet utilisateur
    exists = TacheAssignation.objects.filter(
        id_tache_id=task_id, id_utilisateur=request.user.id, id_tache__id_projet=projet_id
    ).exists()
    if not exists:
        return JsonResponse({'ok': False, 'error': 'not_found'}, status=404)

    with connection.cursor() as c:
        c.execute(
            "UPDATE tache_assignation SET statut=%s WHERE id_tache=%s AND id_utilisateur=%s",
            [new_status, task_id, request.user.id]
        )

    return JsonResponse({'ok': True})

from django.http import HttpResponseForbidden

@login_required
@user_passes_test(is_manager)
def manager_employee_board(request, projet_id: int, user_id: int):
    """Kanban (lecture seule) d’un employé sur un projet, vu par le manager du projet."""
    projet = get_object_or_404(Projet, pk=projet_id, id_manager=request.user)
    employe = get_object_or_404(Utilisateur, pk=user_id, role='employe')

    # Vérifier que l’employé est bien membre du projet
    if not ProjetMembre.objects.filter(id_projet=projet.id, id_utilisateur=employe.id).exists():
        return HttpResponseForbidden("Cet employé n'appartient pas à ce projet.")

    # Récupérer les tâches de CE projet assignées à CET employé
    assignations = (
        TacheAssignation.objects.select_related('id_tache')
        .filter(id_utilisateur=employe.id, id_tache__id_projet=projet.id)
    )

    par_statut = {s: [] for s in ['a_faire', 'en_cours', 'en_pause', 'bloque', 'termine']}
    for a in assignations:
        par_statut.setdefault(a.statut, []).append(a.id_tache)

    return render(request, 'manager/kanban_employe.html', {
        'projet': projet,
        'employe': employe,
        'par_statut': par_statut,
    })
