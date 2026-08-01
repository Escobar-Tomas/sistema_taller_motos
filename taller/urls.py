from django.urls import path
from .views import (
    OrdenTrabajoCreateView, OrdenTrabajoListView, OrdenTrabajoDetailView, OrdenTrabajoPrintView, OrdenTrabajoUpdateView,
    ClienteCreateView, 
    MotocicletaCreateView, 
    RepuestoCreateView, 
    ServicioCreateView,
    DiagnosticoUpdateView
    )

app_name = 'taller'

urlpatterns = [
    path('', OrdenTrabajoListView.as_view(), name='lista_ordenes'),

    path('orden/<int:pk>/', OrdenTrabajoDetailView.as_view(), name='detalle_orden'),

    path('orden/nueva/', OrdenTrabajoCreateView.as_view(), name='crear_orden'),

    path('orden/<int:pk>/estado/', OrdenTrabajoUpdateView.as_view(), name='cambiar_estado'),

    # Rutas de Clientes y Motos
    path('cliente/nuevo/', ClienteCreateView.as_view(), name='crear_cliente'),
    path('moto/nueva/', MotocicletaCreateView.as_view(), name='crear_moto'),

    path('orden/<int:pk>/repuesto/nuevo/', RepuestoCreateView.as_view(), name='crear_repuesto'),

    path('orden/<int:pk>/servicio/nuevo/', ServicioCreateView.as_view(), name='crear_servicio'),

    path('orden/<int:pk>/diagnostico/', DiagnosticoUpdateView.as_view(), name='editar_diagnostico'),

    path('orden/<int:pk>/imprimir/', OrdenTrabajoPrintView.as_view(), name='imprimir_orden'),
]