from django.db import models
from django.contrib.auth.models import User 

class Empleado(models.Model):
    ROLES = [
        ('MECANICO', 'Mecánico'),
        ('ASESOR', 'Asesor de Servicio'),
        ('ADMIN', 'Jefe de Taller / Admin'),
    ]

    usuario = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='empleado_perfil')
    
    nombre_completo = models.CharField(max_length=150)
    rol = models.CharField(max_length=20, choices=ROLES, default='MECANICO')

    def __str__(self):
        return f"{self.nombre_completo} ({self.get_rol_display()})"