from django.db.models import Q
from django.views.generic import ListView, DetailView
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, render
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

from django.http import JsonResponse
import json
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.urls import reverse

from usuarios.models import Empleado
from vehiculos.models import Cliente, Motocicleta
from .models import OTRepuesto, OTServicio, OrdenTrabajo
from django.db.models import Count

@login_required
def dashboard_principal(request):
    # 1. Buscamos el perfil de empleado de forma segura en la BD
    empleado_actual = Empleado.objects.filter(usuario=request.user).first()
    
    # Validamos si tiene un rol con privilegios amplios (Asesor o Admin)
    es_admin_o_asesor = False
    if empleado_actual and empleado_actual.rol in ['ASESOR', 'ADMIN']: 
        es_admin_o_asesor = True
    
    # 2. Filtramos las Órdenes de Trabajo
    if es_admin_o_asesor or request.user.is_superuser:
        # Administradores, Asesores y Superusuarios ven todo
        ots = OrdenTrabajo.objects.all().order_by('-fecha_ingreso')
    else:
        # Los mecánicos ven SOLO sus órdenes asignadas
        ots = OrdenTrabajo.objects.filter(mecanico_lider__usuario=request.user).order_by('-fecha_ingreso')
    
    # 3. Calculamos los contadores dinámicos
    conteos = ots.values('estado_ot').annotate(total=Count('estado_ot'))
    dict_conteos = {c['estado_ot']: c['total'] for c in conteos}
    
    estados_disponibles = OrdenTrabajo._meta.get_field('estado_ot').choices
    
    estadisticas = []
    for valor, etiqueta in estados_disponibles:
        estadisticas.append({
            'etiqueta': etiqueta,
            'total': dict_conteos.get(valor, 0)
        })

    return render(request, 'taller/dashboard_principal.html', {
        'object_list': ots, 
        'estadisticas': estadisticas,
        'es_admin_o_asesor': es_admin_o_asesor  # Cambiamos el nombre de la variable
    })

class OrdenTrabajoDetailView(LoginRequiredMixin,DetailView):
    model = OrdenTrabajo
    template_name = 'taller/orden_detail.html'
    context_object_name = 'ot' #orden de trabajo

class OrdenTrabajoPrintView(LoginRequiredMixin, DetailView):
    model = OrdenTrabajo
    template_name = 'taller/orden_print.html'
    context_object_name = 'ot'

@require_POST
def actualizar_estado_ajax(request, pk):
    orden = get_object_or_404(OrdenTrabajo, pk=pk)
    
    # Candado de seguridad absoluto
    if orden.estado_ot == 'ENTREGADA':
        return JsonResponse({'status': 'error', 'message': 'Operación denegada: La orden está ENTREGADA y es inmutable.'})
        
    data = json.loads(request.body)
    nuevo_estado = data.get('estado_ot')
    
    # Prevenir que una orden finalizada retroceda accidentalmente (opcional pero recomendado)
    if orden.estado_ot == 'FINALIZADA' and nuevo_estado not in ['ENTREGADA', 'REPARACION']:
         return JsonResponse({'status': 'error', 'message': 'Una orden finalizada solo puede ser entregada o devuelta a reparación.'})
         
    orden.estado_ot = nuevo_estado
    orden.save()
    return JsonResponse({'status': 'success', 'nuevo_estado': orden.get_estado_ot_display()})

@require_POST
def agregar_servicio_ajax(request, pk):
    orden = get_object_or_404(OrdenTrabajo, pk=pk)

    if orden.estado_ot == 'ENTREGADA':
        return JsonResponse({'status': 'error', 'message': 'Operación denegada: La orden está ENTREGADA y es inmutable.'})

    data = json.loads(request.body)
    
    servicio = OTServicio.objects.create(
        orden_trabajo=orden,
        descripcion_tarea=data.get('descripcion'),
        horas_estimadas=data.get('horas'),
        precio_mano_obra=data.get('precio')
    )
    return JsonResponse({
        'status': 'success', 
        'descripcion': servicio.descripcion_tarea,
        'horas': servicio.horas_estimadas,
        'precio': servicio.precio_mano_obra
    })

@require_POST
def actualizar_diagnostico_ajax(request, pk):
    orden = get_object_or_404(OrdenTrabajo, pk=pk)

    if orden.estado_ot == 'ENTREGADA':
        return JsonResponse({'status': 'error', 'message': 'Operación denegada: La orden está ENTREGADA y es inmutable.'})
    
    # Validamos que no se modifique si ya está avanzada (Opcional, según tus reglas)
    if orden.estado_ot not in ['PENDIENTE', 'DIAGNOSTICO']:
        return JsonResponse({'status': 'error', 'message': 'No se puede modificar el diagnóstico en este estado.'})
        
    try:
        data = json.loads(request.body)
        orden.diagnostico_mecanico = data.get('diagnostico')
        orden.save()
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
def agregar_repuesto_ajax(request, pk):
    orden = get_object_or_404(OrdenTrabajo, pk=pk)

    if orden.estado_ot == 'ENTREGADA':
        return JsonResponse({'status': 'error', 'message': 'Operación denegada: La orden está ENTREGADA y es inmutable.'})
    
    if orden.estado_ot in ['FINALIZADA', 'ENTREGADA']:
        return JsonResponse({'status': 'error', 'message': 'No se pueden agregar repuestos a una orden cerrada.'})
        
    try:
        data = json.loads(request.body)
        repuesto = OTRepuesto.objects.create(
            orden_trabajo=orden,
            cantidad=data.get('cantidad'),
            descripcion_repuesto=data.get('descripcion'),
            costo_taller=data.get('costo_taller'),
            precio_cliente=data.get('precio_cliente')
        )
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
@login_required
def crear_cliente_ajax(request):
    try:
        data = json.loads(request.body)
        cliente = Cliente.objects.create(
            nombre_completo=data.get('nombre_completo'),
            telefono=data.get('telefono')
        )
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
@login_required
def editar_cliente_ajax(request, cliente_id):
    cliente = get_object_or_404(Cliente, pk=cliente_id, activo=True)
    try:
        data = json.loads(request.body)
        cliente.nombre_completo = data.get('nombre_completo', cliente.nombre_completo)
        cliente.telefono = data.get('telefono', cliente.telefono)
        cliente.save()
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
@login_required
def borrar_cliente_ajax(request, cliente_id):
    cliente = get_object_or_404(Cliente, pk=cliente_id)
    cliente.activo = False
    cliente.save()
    return JsonResponse({'status': 'success'})

@require_POST
@login_required
def crear_moto_ajax(request):
    try:
        data = json.loads(request.body)
        cliente = get_object_or_404(Cliente, pk=data.get('cliente_id'))
        
        moto = Motocicleta.objects.create(
            cliente_actual=cliente,
            dominio_patente=data.get('dominio_patente'),
            marca_modelo=data.get('marca_modelo'),
            anio=data.get('anio'),
            kilometraje_actual=data.get('kilometraje_actual')
        )
        return JsonResponse({
            'status': 'success', 
            'id': moto.id, 
            'patente': moto.dominio_patente
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@login_required
def clientes_dashboard(request):
    # Solo traemos los clientes activos
    clientes = Cliente.objects.filter(activo=True).order_by('nombre_completo')
    return render(request, 'taller/clientes_dashboard.html', {'clientes': clientes})

@login_required
def obtener_perfil_cliente_ajax(request, cliente_id):
    cliente = get_object_or_404(Cliente, pk=cliente_id, activo=True)
    motos = cliente.motos.all() # Usamos el related_name='motos'
    ordenes = OrdenTrabajo.objects.filter(moto__cliente_actual=cliente).order_by('-fecha_ingreso')
    
    data = {
        'id': cliente.id,
        'nombre_completo': cliente.nombre_completo,
        'telefono': cliente.telefono,
        # 👇 Aquí agregamos el 'id': m.id 👇
        'motos': [{'id': m.id, 'patente': m.dominio_patente, 'marca': m.marca_modelo} for m in motos],
        'ordenes': [{
            'id': ot.id, 
            'fecha': ot.fecha_ingreso.strftime("%d/%m/%Y"), 
            'estado': ot.get_estado_ot_display(),
            'total': float(ot.total_general) # Convertimos a float para JSON
        } for ot in ordenes]
    }
    return JsonResponse({'status': 'success', 'data': data})

@login_required
def motos_dashboard(request):
    # Usamos select_related para optimizar la carga del nombre del cliente
    motos = Motocicleta.objects.select_related('cliente_actual').filter(activo=True).order_by('dominio_patente')
    clientes = Cliente.objects.filter(activo=True).order_by('nombre_completo')
    return render(request, 'taller/motos_dashboard.html', {'motos': motos, 'clientes': clientes})

@login_required
def obtener_perfil_moto_ajax(request, moto_id):
    moto = get_object_or_404(Motocicleta, pk=moto_id, activo=True)
    ordenes = OrdenTrabajo.objects.filter(moto=moto).order_by('-fecha_ingreso')
    
    data = {
        'id': moto.id,
        'patente': moto.dominio_patente,
        'marca': moto.marca_modelo,
        'anio': moto.anio,
        'km': moto.kilometraje_actual,
        'cliente': moto.cliente_actual.nombre_completo,
        'cliente_tel': moto.cliente_actual.telefono,
        'ordenes': [{
            'id': ot.id, 
            'fecha': ot.fecha_ingreso.strftime("%d/%m/%Y"), 
            'estado': ot.get_estado_ot_display(),
            'total': float(ot.total_general)
        } for ot in ordenes]
    }
    return JsonResponse({'status': 'success', 'data': data})

@require_POST
@login_required
def editar_moto_ajax(request, moto_id):
    moto = get_object_or_404(Motocicleta, pk=moto_id, activo=True)
    try:
        data = json.loads(request.body)
        
        # Validamos si se cambió el dueño
        if 'cliente_id' in data and str(moto.cliente_actual.id) != str(data['cliente_id']):
            nuevo_cliente = get_object_or_404(Cliente, pk=data['cliente_id'])
            moto.cliente_actual = nuevo_cliente
            
        moto.dominio_patente = data.get('dominio_patente', moto.dominio_patente)
        moto.marca_modelo = data.get('marca_modelo', moto.marca_modelo)
        moto.anio = data.get('anio', moto.anio)
        moto.kilometraje_actual = data.get('kilometraje_actual', moto.kilometraje_actual)
        
        moto.save()
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
@login_required
def borrar_moto_ajax(request, moto_id):
    moto = get_object_or_404(Motocicleta, pk=moto_id)
    moto.activo = False
    moto.save()
    return JsonResponse({'status': 'success'})

@login_required
def obtener_resumen_ot_ajax(request, pk):
    ot = get_object_or_404(OrdenTrabajo, pk=pk)
    data = {
        'id': ot.id,
        'patente': ot.moto.dominio_patente,
        'marca': ot.moto.marca_modelo,
        'cliente': ot.moto.cliente_actual.nombre_completo,
        'estado': ot.get_estado_ot_display(),
        'falla': ot.falla_reportada,
        'mecanico': ot.mecanico_lider.nombre_completo if ot.mecanico_lider else "Sin Asignar",
        'fecha': ot.fecha_ingreso.strftime("%d/%m/%Y %H:%M"),
        'km': ot.kilometraje_ingreso,
        'total': float(ot.total_general),
        # Generamos la URL dinámicamente para el botón "Abrir Panel de Trabajo"
        'url_detalle': reverse('taller:detalle_orden', args=[ot.id]) # Ajusta 'detalle_orden' si tu name en urls.py es distinto
    }
    return JsonResponse({'status': 'success', 'data': data})

@require_POST
@login_required
def crear_orden_ajax(request):
    try:
        data = json.loads(request.body)
        
        # Obtenemos la moto
        moto = get_object_or_404(Motocicleta, pk=data.get('moto_id'))
        
        # Creamos la orden. 
        # NOTA: Ajusta 'mecanico_lider_id' según cómo se llame el ForeignKey en tu modelo OrdenTrabajo
        ot = OrdenTrabajo.objects.create(
            moto=moto,
            mecanico_lider_id=data.get('mecanico_id'),
            kilometraje_ingreso=data.get('km'),
            falla_reportada=data.get('falla'),
            estado_ot='PENDIENTE' # Estado inicial por defecto
        )
        
        # Devolvemos el ID de la orden y la URL para redirigir al asesor de inmediato
        url_redireccion = reverse('taller:detalle_orden', args=[ot.id])
        return JsonResponse({'status': 'success', 'ot_id': ot.id, 'url': url_redireccion})
        
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@login_required
def cargar_datos_nueva_ot_ajax(request):
    # Buscamos los mecánicos activos y las motos activas
    mecanicos = Empleado.objects.filter(usuario__is_active=True)
    motos = Motocicleta.objects.filter(activo=True).order_by('dominio_patente')

    data = {
        'mecanicos': [{'id': m.id, 'nombre': m.nombre_completo} for m in mecanicos],
        'motos': [{'id': m.id, 'patente': m.dominio_patente, 'marca': m.marca_modelo} for m in motos]
    }
    return JsonResponse({'status': 'success', 'data': data})