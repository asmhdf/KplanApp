# accounts/models.py
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.hashers import make_password

DISPO_CHOICES = (('sur site', 'Sur site'), ('à distance', 'À distance'))
ROLE_CHOICES = (('manager', 'Manager'), ('employe', 'Employé'))

class UtilisateurManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email obligatoire")
        email = self.normalize_email(email)
        extra_fields.setdefault('role', 'employe')
        user = self.model(email=email, **extra_fields)
        if not password:
            raise ValueError("Mot de passe obligatoire")
        user.password = make_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'manager')
        return self.create_user(email, password, **extra_fields)

class Utilisateur(AbstractBaseUser, PermissionsMixin):
    # **FORCÉ EN INT** pour coller à MySQL
    id = models.IntegerField(primary_key=True, db_column='id')

    nom = models.CharField(max_length=100, db_column='nom')
    profession = models.CharField(max_length=100, blank=True, null=True, db_column='profession')
    skills = models.TextField(blank=True, null=True, db_column='skills')
    disponibilite = models.CharField(max_length=20, choices=DISPO_CHOICES, default='sur site', db_column='disponibilite')
    experience = models.IntegerField(blank=True, null=True, db_column='experience')
    rendement = models.IntegerField(blank=True, null=True, db_column='rendement')
    occupation = models.TextField(blank=True, null=True, db_column='occupation')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='employe', db_column='role')

    email = models.EmailField(max_length=150, unique=True, db_column='email')
    password = models.CharField(max_length=255, db_column='mot_de_passe')
    last_login = models.DateTimeField(blank=True, null=True, db_column='last_login')  # correspond à la colonne ajoutée en SQL

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UtilisateurManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nom']

    class Meta:
        db_table = 'utilisateur'
        managed = False  # la table existe déjà
        
from django.db import models
from django.apps import apps

# déjà défini plus haut :
# Utilisateur = apps.get_model('accounts', 'Utilisateur')

class Projet(models.Model):
    id = models.AutoField(primary_key=True, db_column='id')
    nom = models.CharField(max_length=150, db_column='nom')
    id_manager = models.ForeignKey(
        'accounts.Utilisateur',
        db_column='id_manager',
        on_delete=models.CASCADE,
        related_name='projets_gérés'
    )

    class Meta:
        db_table = 'projet'
        managed = False  # table déjà existante


# ⚠️ Table de jointure à PK composite -> on insèrera en SQL brut
class ProjetMembre(models.Model):
    id_projet = models.ForeignKey('accounts.Projet', db_column='id_projet', on_delete=models.CASCADE)
    id_utilisateur = models.ForeignKey('accounts.Utilisateur', db_column='id_utilisateur', on_delete=models.CASCADE)

    class Meta:
        db_table = 'projet_membre'
        managed = False
        unique_together = (('id_projet', 'id_utilisateur'),)  # info pour Django

class Tache(models.Model):
    id = models.AutoField(primary_key=True, db_column='id')
    titre = models.CharField(max_length=150, db_column='titre')
    description = models.TextField(blank=True, null=True, db_column='description')
    id_projet = models.ForeignKey('accounts.Projet', db_column='id_projet', on_delete=models.CASCADE, related_name='taches')

    class Meta:
        db_table = 'tache'
        managed = False

class TacheAssignation(models.Model):
    # Déclare une "fausse" PK pour empêcher Django d'ajouter un champ id inexistant
    id_tache = models.ForeignKey(
        'accounts.Tache',
        db_column='id_tache',
        on_delete=models.CASCADE,
        primary_key=True,                 # <-- important
        related_name='assignations'
    )
    id_utilisateur = models.ForeignKey(
        'accounts.Utilisateur',
        db_column='id_utilisateur',
        on_delete=models.CASCADE,
        related_name='assignations'
    )
    statut = models.CharField(max_length=20, db_column='statut', default='a_faire')

    class Meta:
        db_table = 'tache_assignation'
        managed = False
        unique_together = (('id_tache', 'id_utilisateur'),)

