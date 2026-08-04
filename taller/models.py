from django.db import models
from vehiculos.models import Motocicleta
from usuarios.models import Empleado
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

class OrdenTrabajo(models.Model):
    ESTADOS_OT = [
        ('PENDIENTE', 'Pendiente de Revisión'),
        ('DIAGNOSTICO', 'En Diagnóstico'),
        ('PRESUPUESTADA', 'Presupuestada'),
        ('ESPERANDO_REP', 'Esperando Repuestos'),
        ('REPARACION', 'En Reparación'),
        ('FINALIZADA', 'Finalizada (Lista para entrega)'),
        ('ENTREGADA', 'Entregada al Cliente'),
    ]

    moto = models.ForeignKey(Motocicleta, on_delete=models.RESTRICT, related_name='ordenes')
    mecanico_lider = models.ForeignKey(Empleado, on_delete=models.RESTRICT)
    
    # auto_now_add=True guarda la fecha y hora exacta en el momento de crear el registro
    fecha_ingreso = models.DateTimeField(auto_now_add=True)
    kilometraje_ingreso = models.PositiveIntegerField()
    
    falla_reportada = models.TextField()
    diagnostico_mecanico = models.TextField(blank=True, null=True) # Puede estar vacío al ingresar
    
    estado_ot = models.CharField(max_length=20, choices=ESTADOS_OT, default='PENDIENTE')

    def __str__(self):
        return f"OT-{self.id} | {self.moto.dominio_patente}"

    def clean(self):
        super().clean()
        
        # Validaciones de Estado (Solo si la orden ya existe en la base de datos)
        if self.pk:
            # Obtenemos el estado original directamente de la base de datos
            orden_original = OrdenTrabajo.objects.get(pk=self.pk)
            estado_anterior = orden_original.estado_ot
            estado_nuevo = self.estado_ot

            # 1. Regla: Si está ENTREGADA, queda congelada y no se puede cambiar el estado
            if estado_anterior == 'ENTREGADA' and estado_nuevo != 'ENTREGADA':
                raise ValidationError({
                    'estado_ot': 'Esta orden ya fue entregada al cliente. No se puede revertir su estado.'
                })

            # 2. Regla: Exigir diagnóstico para avanzar a PRESUPUESTADA
            if estado_nuevo == 'PRESUPUESTADA' and not self.diagnostico_mecanico:
                raise ValidationError({
                    'estado_ot': 'No puedes presupuestar la orden sin antes cargar el diagnóstico mecánico.'
                })

            # 3. Máquina de Estados: Definir qué transiciones son válidas
            transiciones_validas = {
                'PENDIENTE': ['DIAGNOSTICO'],
                'DIAGNOSTICO': ['PRESUPUESTADA'],
                'PRESUPUESTADA': ['ESPERANDO_REP', 'REPARACION'],
                'ESPERANDO_REP': ['REPARACION'],
                'REPARACION': ['FINALIZADA', 'ESPERANDO_REP'], # Puede volver a esperar repuestos si hace falta
                'FINALIZADA': ['ENTREGADA', 'REPARACION'],     # Puede volver a reparación si falla la prueba final
                'ENTREGADA': []                                # Fin del ciclo
            }

            # Verificamos si el usuario está intentando un salto de estado prohibido
            if estado_anterior != estado_nuevo:
                estados_permitidos = transiciones_validas.get(estado_anterior, [])
                if estado_nuevo not in estados_permitidos:
                    raise ValidationError({
                        'estado_ot': f'Transición inválida. Una orden "{orden_original.get_estado_ot_display()}" no puede pasar directamente a "{self.get_estado_ot_display()}".'
                    })

    @property
    def total_servicios(self):
        # Suma el precio de toda la mano de obra asociada a esta orden
        return sum(servicio.precio_mano_obra for servicio in self.servicios.all())

    @property
    def total_repuestos(self):
        # Suma (cantidad * precio) de todos los repuestos asociados
        return sum(repuesto.cantidad * repuesto.precio_cliente for repuesto in self.repuestos.all())

    @property
    def total_general(self):
        # La suma total definitiva
        return self.total_servicios + self.total_repuestos

class OTServicio(models.Model):
    orden_trabajo = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='servicios')
    descripcion_tarea = models.CharField(max_length=200)
    horas_estimadas = models.DecimalField(max_digits=5, decimal_places=2)
    precio_mano_obra = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.descripcion_tarea} (OT-{self.orden_trabajo.id})"

class OTRepuesto(models.Model):
    orden_trabajo = models.ForeignKey(OrdenTrabajo, on_delete=models.CASCADE, related_name='repuestos')
    descripcion_repuesto = models.CharField(max_length=200)
    cantidad = models.DecimalField(max_digits=5, decimal_places=2)
    costo_taller = models.DecimalField(max_digits=10, decimal_places=2)
    precio_cliente = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.cantidad}x {self.descripcion_repuesto} (OT-{self.orden_trabajo.id})"
