from django.db.models import Q
from django.views.generic import CreateView, ListView, DetailView, UpdateView
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

from vehiculos.models import Cliente, Motocicleta
from .models import OTRepuesto, OTServicio, OrdenTrabajo

class AsesorRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        # Si es el superusuario original (vos), pasa directo
        if self.request.user.is_superuser:
            return True
            
        # Si es un empleado normal, verificamos su rol
        # Usamos 'empleado_perfil' que es el related_name que definimos en models.py
        if hasattr(self.request.user, 'empleado_perfil'):
            return self.request.user.empleado_perfil.rol in ['ASESOR', 'ADMIN']
            
        return False

class OrdenTrabajoListView(LoginRequiredMixin, ListView):
    model = OrdenTrabajo
    template_name = 'taller/orden_list.html'
    context_object_name = 'ordenes'

    def chequear_si_es_asesor(self):
        # Creamos esta función rápida para no repetir la lógica
        user = self.request.user
        if user.is_superuser:
            return True
        if hasattr(user, 'empleado_perfil'):
            return user.empleado_perfil.rol in ['ASESOR', 'ADMIN']
        return False

    def get_queryset(self):
        es_asesor = self.chequear_si_es_asesor()
        queryset = OrdenTrabajo.objects.all().order_by('-fecha_ingreso')
        
        # SI ES MECÁNICO, filtramos por sus órdenes usando el puente
        if not es_asesor:
            queryset = queryset.filter(mecanico_lider__usuario=self.request.user)
            
        query = self.request.GET.get('q')
        if query:
            filtros = Q(moto__dominio_patente__icontains=query)
            if query.isdigit():
                filtros |= Q(id=query)
            queryset = queryset.filter(filtros)
            
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        queryset = self.get_queryset()
        
        context['total_activas'] = queryset.count()
        context['pendientes'] = queryset.filter(estado_ot='PENDIENTE').count()
        context['en_reparacion'] = queryset.filter(estado_ot='REPARACION').count()
        context['esperando_rep'] = queryset.filter(estado_ot='ESPERANDO_REP').count()
        context['finalizadas'] = queryset.filter(estado_ot='FINALIZADA').count()
        
        # Le enviamos al HTML si es asesor o no, para ocultar los botones
        context['es_asesor'] = self.chequear_si_es_asesor()
        
        return context

class OrdenTrabajoDetailView(LoginRequiredMixin,DetailView):
    model = OrdenTrabajo
    template_name = 'taller/orden_detail.html'
    context_object_name = 'ot' #orden de trabajo

class OrdenTrabajoUpdateView(LoginRequiredMixin,UpdateView):
    model = OrdenTrabajo
    template_name = 'taller/orden_form.html'
    
    # Solo permitimos editar este campo específico
    fields = ['estado_ot'] 

    def get_success_url(self):
        # Al guardar, volvemos al detalle de esta misma orden
        return reverse_lazy('taller:detalle_orden', kwargs={'pk': self.object.pk})

class OrdenTrabajoCreateView(LoginRequiredMixin, AsesorRequiredMixin, CreateView):
    model = OrdenTrabajo
    template_name = 'taller/orden_form.html'
    fields = ['moto', 'mecanico_lider', 'kilometraje_ingreso', 'falla_reportada', 'estado_ot']
    
    def get_success_url(self):
        return reverse_lazy('taller:detalle_orden', kwargs={'pk': self.object.pk})

class ClienteCreateView(LoginRequiredMixin, AsesorRequiredMixin, CreateView):
    model = Cliente
    template_name = 'taller/cliente_form.html'
    fields = '__all__'
    success_url = reverse_lazy('taller:lista_ordenes')

class MotocicletaCreateView(LoginRequiredMixin, AsesorRequiredMixin, CreateView):
    model = Motocicleta
    template_name = 'taller/motocicleta_form.html'
    fields = '__all__'
    success_url = reverse_lazy('taller:lista_ordenes')

class RepuestoCreateView(LoginRequiredMixin,CreateView):
    model = OTRepuesto
    template_name = 'taller/repuesto_form.html'
    
    # IMPORTANTE: No incluimos la clave foránea a la orden aquí porque la conectaremos por código
    fields = ['cantidad', 'descripcion_repuesto', 'costo_taller', 'precio_cliente']

    def form_valid(self, form):
        # Capturamos el ID (pk) de la orden que viene en la URL
        orden_id = self.kwargs.get('pk')
        orden = get_object_or_404(OrdenTrabajo, pk=orden_id)
        
        # Le decimos al repuesto a qué orden pertenece ANTES de guardarlo
        # (Si en tu modelo le pusiste otro nombre a la clave foránea, cambialo acá. Ej: form.instance.ot = orden)
        form.instance.orden_trabajo = orden 
        return super().form_valid(form)

    def get_success_url(self):
        # Volvemos a la pantalla de detalle de esta misma orden
        return reverse_lazy('taller:detalle_orden', kwargs={'pk': self.kwargs.get('pk')})
    
class ServicioCreateView(LoginRequiredMixin,CreateView):
    model = OTServicio
    template_name = 'taller/servicio_form.html'
    
    # Campos que el mecánico o asesor va a llenar
    fields = ['descripcion_tarea', 'horas_estimadas', 'precio_mano_obra']

    def form_valid(self, form):
        # Capturamos la orden desde la URL y la vinculamos
        orden_id = self.kwargs.get('pk')
        orden = get_object_or_404(OrdenTrabajo, pk=orden_id)
        
        # Asignamos la orden antes de guardar
        form.instance.orden_trabajo = orden 
        return super().form_valid(form)

    def get_success_url(self):
        # Volvemos a la pantalla de detalle
        return reverse_lazy('taller:detalle_orden', kwargs={'pk': self.kwargs.get('pk')})

class DiagnosticoUpdateView(LoginRequiredMixin,UpdateView):
    model = OrdenTrabajo
    template_name = 'taller/diagnostico_form.html'
    
    # Solo mostramos el cuadro de texto del diagnóstico
    fields = ['diagnostico_mecanico']

    def get_success_url(self):
        # Al guardar, volvemos a la pantalla de la orden
        return reverse_lazy('taller:detalle_orden', kwargs={'pk': self.object.pk})

class OrdenTrabajoPrintView(LoginRequiredMixin, DetailView):
    model = OrdenTrabajo
    template_name = 'taller/orden_print.html'
    context_object_name = 'ot'