from django.contrib.auth.models import User
from django.db import models
from django.core.validators import MinValueValidator

class Cliente(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    documento = models.CharField(max_length=30, unique=True)
    telefono = models.CharField(max_length=20)
    class Meta:
        ordering = ["usuario__first_name"]
    def __str__(self):
        return f"{self.usuario.get_full_name()} - {self.documento}"

class Vehiculo(models.Model):
    MOTO = "MOTO"; AUTO = "AUTO"
    TIPOS = [(MOTO, "Moto"), (AUTO, "Automóvil")]
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="vehiculos")
    tipo = models.CharField(max_length=10, choices=TIPOS)
    placa = models.CharField(max_length=10, unique=True)
    marca = models.CharField(max_length=40)
    modelo = models.CharField(max_length=40)
    color = models.CharField(max_length=30)
    def __str__(self): return f"{self.placa} ({self.get_tipo_display()})"

class Espacio(models.Model):
    DISPONIBLE = "DISPONIBLE"; OCUPADO = "OCUPADO"; RESERVADO = "RESERVADO"; FUERA = "FUERA"
    ESTADOS = [(DISPONIBLE,"Disponible"),(OCUPADO,"Ocupado"),(RESERVADO,"Reservado"),(FUERA,"Fuera de servicio")]
    codigo = models.CharField(max_length=10, unique=True)
    tipo = models.CharField(max_length=10, choices=Vehiculo.TIPOS)
    estado = models.CharField(max_length=15, choices=ESTADOS, default=DISPONIBLE)
    activo = models.BooleanField(default=True)
    def __str__(self): return self.codigo

class Tarifa(models.Model):
    HORA="HORA"; MEDIA="MEDIA"; JORNADA="JORNADA"; MENSUAL="MENSUAL"
    TIPOS = [(HORA,"Por hora"),(MEDIA,"Media jornada"),(JORNADA,"Jornada completa"),(MENSUAL,"Mensualidad")]
    tipo_vehiculo = models.CharField(max_length=10, choices=Vehiculo.TIPOS)
    tipo_tarifa = models.CharField(max_length=10, choices=TIPOS)
    valor = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    activo = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["tipo_vehiculo","tipo_tarifa"], name="uq_tarifa_tipo")]
    def __str__(self): return f"{self.get_tipo_vehiculo_display()} - {self.get_tipo_tarifa_display()}"

class Reserva(models.Model):
    PENDIENTE="PENDIENTE"; CONFIRMADA="CONFIRMADA"; EN_CURSO="EN_CURSO"; FINALIZADA="FINALIZADA"; CANCELADA="CANCELADA"
    ESTADOS=[(PENDIENTE,"Pendiente"),(CONFIRMADA,"Confirmada"),(EN_CURSO,"En curso"),(FINALIZADA,"Finalizada"),(CANCELADA,"Cancelada")]
    cliente=models.ForeignKey(Cliente,on_delete=models.CASCADE,related_name="reservas")
    vehiculo=models.ForeignKey(Vehiculo,on_delete=models.PROTECT,related_name="reservas")
    espacio=models.ForeignKey(Espacio,on_delete=models.PROTECT,related_name="reservas")
    entrada=models.DateTimeField()
    salida=models.DateTimeField()
    precio=models.DecimalField(max_digits=10,decimal_places=2)
    estado=models.CharField(max_length=15,choices=ESTADOS,default=PENDIENTE)
    pago_confirmado=models.BooleanField(default=False)
    fecha_pago=models.DateTimeField(null=True,blank=True)
    creada=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-entrada"]
    def __str__(self): return f"#{self.pk} - {self.vehiculo.placa}"
