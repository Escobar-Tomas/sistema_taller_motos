from django.contrib import admin
from .models import Empleado

@admin.register(Empleado)
class EmpleadoAdmin(admin.ModelAdmin):
    list_display = ('nombre_completo', 'rol')
    list_filter = ('rol',)
    search_fields = ('nombre_completo',)