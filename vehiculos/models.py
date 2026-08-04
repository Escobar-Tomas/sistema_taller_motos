from django.db import models

class Cliente(models.Model):
    nombre_completo = models.CharField(max_length=150)
    telefono = models.CharField(max_length=20)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre_completo

class Motocicleta(models.Model):
    # related_name='motos' nos permite buscar fácilmente todas las motos de un cliente
    cliente_actual = models.ForeignKey(Cliente, on_delete=models.RESTRICT, related_name='motos')
    dominio_patente = models.CharField(max_length=15, unique=True)
    marca_modelo = models.CharField(max_length=100)
    anio = models.PositiveIntegerField(verbose_name="Año")
    kilometraje_actual = models.PositiveIntegerField()
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.dominio_patente} - {self.marca_modelo}"