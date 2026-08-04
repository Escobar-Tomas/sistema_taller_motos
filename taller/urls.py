from django.urls import path
from .views import (
    dashboard_principal, 

    OrdenTrabajoDetailView, OrdenTrabajoPrintView,

    agregar_servicio_ajax, 
    actualizar_estado_ajax, 
    actualizar_diagnostico_ajax, 

    clientes_dashboard, crear_cliente_ajax, crear_orden_ajax, editar_cliente_ajax, borrar_cliente_ajax, obtener_perfil_cliente_ajax,
    
    motos_dashboard, crear_moto_ajax, editar_moto_ajax, obtener_perfil_moto_ajax, borrar_moto_ajax,

    agregar_repuesto_ajax, obtener_resumen_ot_ajax, cargar_datos_nueva_ot_ajax
    )

app_name = 'taller'

urlpatterns = [
    path('', dashboard_principal, name='dashboard_principal'),
    path('orden/<int:pk>/', OrdenTrabajoDetailView.as_view(), name='detalle_orden'),

    path('orden/<int:pk>/imprimir/', OrdenTrabajoPrintView.as_view(), name='imprimir_orden'),

    path('orden/<int:pk>/estado/ajax/', actualizar_estado_ajax, name='ajax_estado'),
    path('orden/<int:pk>/servicio/ajax/', agregar_servicio_ajax, name='ajax_servicio'),
    path('orden/<int:pk>/diagnostico/ajax/', actualizar_diagnostico_ajax, name='ajax_diagnostico'),
    path('orden/<int:pk>/repuesto/ajax/', agregar_repuesto_ajax, name='ajax_repuesto'),

    path('moto/ajax/nueva/', crear_moto_ajax, name='ajax_nueva_moto'),

    path('clientes/', clientes_dashboard, name='clientes_dashboard'),
    path('cliente/ajax/nuevo/', crear_cliente_ajax, name='ajax_nuevo_cliente'),
    path('clientes/<int:cliente_id>/editar/', editar_cliente_ajax, name='ajax_editar_cliente'),
    path('clientes/<int:cliente_id>/borrar/', borrar_cliente_ajax, name='ajax_borrar_cliente'),
    path('clientes/<int:cliente_id>/perfil/', obtener_perfil_cliente_ajax, name='ajax_perfil_cliente'),

    path('motos/', motos_dashboard, name='motos_dashboard'),
    path('motos/<int:moto_id>/perfil/', obtener_perfil_moto_ajax, name='ajax_perfil_moto'),
    path('motos/<int:moto_id>/editar/', editar_moto_ajax, name='ajax_editar_moto'),
    path('motos/<int:moto_id>/borrar/', borrar_moto_ajax, name='ajax_borrar_moto'),

    path('orden/<int:pk>/resumen/', obtener_resumen_ot_ajax, name='ajax_resumen_ot'),
    path('orden/ajax/nueva/', crear_orden_ajax, name='ajax_nueva_ot'),
    path('orden/ajax/datos-formulario/', cargar_datos_nueva_ot_ajax, name='ajax_datos_nueva_ot')
]