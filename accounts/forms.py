from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.hashers import make_password

User = get_user_model()

class SignupForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmer le mot de passe", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ('email', 'nom')

    def clean_password2(self):
        p1 = self.cleaned_data.get('password1')
        p2 = self.cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        validate_password(p2)
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.password = make_password(self.cleaned_data['password1'])
        if not getattr(user, 'role', None):
            user.role = 'employe'   # filet de sécurité
        if commit:
            user.save()
        return user

from django import forms
from django.apps import apps

DISPO_CHOICES = (('sur site', 'Sur site'), ('à distance', 'À distance'))

Utilisateur = apps.get_model('accounts', 'Utilisateur')

class EmployeUpdateForm(forms.ModelForm):
    disponibilite = forms.ChoiceField(choices=DISPO_CHOICES)
    rendement = forms.IntegerField(min_value=0, max_value=100, help_text="0 à 100")

    class Meta:
        model = Utilisateur
        fields = ['disponibilite', 'rendement']

from django import forms
from django.apps import apps

Utilisateur = apps.get_model('accounts', 'Utilisateur')

class ProjetCreateForm(forms.Form):
    nom = forms.CharField(max_length=150, label="Nom du projet")
    membres = forms.ModelMultipleChoiceField(
        queryset=Utilisateur.objects.filter(role='employe').order_by('nom'),
        required=False,
        label="Membres (employés)"
    )


from django import forms
from django.apps import apps

# 50 titres issus de ton document texte (top 50)
TITRES_TACHES = [
 "Organiser des Solution Maturity Workshops",
 "Rédiger le document stratégique SP2M EMS Execution Strategy",
 "Créer et valider l’EMS High Level Architecture",
 "Études de faisabilité technique",
 "Benchmarking de solutions",
 "Évaluations réglementaires préliminaires",
 "Analyse des risques initiaux",
 "Business case initial",
 "Cartographie des parties prenantes",
 "Analyse de maturité digitale",
 "Évaluation de l’impact environnemental préliminaire",
 "Workshops de vision et alignement stratégique",
 "Pré-audit de sécurité informatique et industrielle",
 "Estimation initiale de ressources humaines",
 "Définition des indicateurs de performance (KPI) initiaux",
 "Traduire le concept EMS en spécifications techniques complètes",
 "Préparer le dossier ITB Folder",
 "Réaliser Technical Bid Analysis & Evaluation (TBA/TBE)",
 "Rédiger des diagrammes fonctionnels",
 "Préparer des estimations budgétaires détaillées",
 "Réaliser des études préliminaires d’intégration",
 "Définir un planning prévisionnel de mise en œuvre",
 "Préparer des clauses techniques pour les contrats",
 "Vérifier la disponibilité des ressources et infrastructures",
 "Rédaction de matrices de conformité",
 "Organisation de réunions techniques fournisseurs",
 "Définition des plans de gestion documentaire",
 "Évaluation des risques fournisseurs",
 "Préparation des plans qualité projet",
 "Création de modèles de rapport standardisés",
 "Pré-dimensionnement d’équipements clés",
 "Revue des documents techniques fournisseurs (VDR)",
 "Vérification compatibilité et intégration EMS",
 "Revue Plan d’Inspection et Test (ITP)",
 "Supervision et validation FAT/IFAT",
 "Études de dimensionnement",
 "Élaborer schémas détaillés (P&ID, électriques)",
 "Préparer maquettes 3D ou modèles BIM",
 "Simuler fonctionnement du système",
 "Rédiger procédures de test supplémentaires",
 "Valider plans cybersécurité systèmes connectés",
 "Organisation design reviews multidisciplinaires",
 "Analyse compatibilité électromagnétique (EMC)",
 "Développement scripts/tests automatisés",
 "Vérification contraintes HSE plans implantation",
 "Intégration exigences réglementaires locales",
 "Prototypage rapide éléments système",
 "Revue cybersécurité avec audits externes",
 "Optimisation architecture réseau",
 "Validation interface SCADA avec EMS",
]

class AssignTaskForm(forms.Form):
    titre = forms.ChoiceField(choices=[(t, t) for t in TITRES_TACHES], label="Titre")
    description = forms.CharField(widget=forms.Textarea(attrs={"rows":3}), required=False, label="Description")
    user_id = forms.IntegerField(widget=forms.HiddenInput())
