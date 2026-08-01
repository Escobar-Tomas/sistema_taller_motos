from django.contrib import admin
from .models import Cliente, Motocicleta

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('nombre_completo', 'telefono')
    search_fields = ('nombre_completo', 'telefono')

@admin.register(Motocicleta)
class MotocicletaAdmin(admin.ModelAdmin):
    # Mostramos los datos clave en la tabla principal
    list_display = ('dominio_patente', 'marca_modelo', 'cliente_actual', 'kilometraje_actual')
    search_fields = ('dominio_patente', 'marca_modelo', 'cliente_actual__nombre_completo')
    list_filter = ('anio',)