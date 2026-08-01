# taller/admin.py
from django.contrib import admin
from .models import OrdenTrabajo, OTServicio, OTRepuesto

class OTServicioInline(admin.TabularInline):
    model = OTServicio
    extra = 1 # Muestra 1 fila vacía por defecto para agregar un nuevo servicio

class OTRepuestoInline(admin.TabularInline):
    model = OTRepuesto
    extra = 1 # Muestra 1 fila vacía por defecto para agregar un nuevo repuesto

@admin.register(OrdenTrabajo)
class OrdenTrabajoAdmin(admin.ModelAdmin):
    list_display = ('id', 'moto', 'mecanico_lider', 'estado_ot', 'fecha_ingreso')
    list_filter = ('estado_ot', 'mecanico_lider', 'fecha_ingreso')
    
    # Permite buscar OTs escribiendo la patente de la moto
    search_fields = ('moto__dominio_patente', 'falla_reportada')
    
    # Agregamos los modelos anidados
    inlines = [OTServicioInline, OTRepuestoInline]