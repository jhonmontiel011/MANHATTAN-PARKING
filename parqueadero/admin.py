from django.contrib import admin

from .models import Cliente, Vehiculo, Espacio, Tarifa, Reserva


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("usuario", "documento", "telefono")
    search_fields = ("usuario__first_name", "usuario__last_name", "usuario__email", "documento", "telefono")
    list_select_related = ("usuario",)


@admin.register(Vehiculo)
class VehiculoAdmin(admin.ModelAdmin):
    list_display = ("placa", "tipo", "marca", "modelo", "cliente")
    list_filter = ("tipo",)
    search_fields = ("placa", "marca", "modelo", "cliente__usuario__email")
    list_select_related = ("cliente__usuario",)


@admin.register(Espacio)
class EspacioAdmin(admin.ModelAdmin):
    list_display = ("codigo", "tipo", "estado", "activo")
    list_filter = ("tipo", "estado", "activo")
    search_fields = ("codigo",)


@admin.register(Tarifa)
class TarifaAdmin(admin.ModelAdmin):
    list_display = ("tipo_vehiculo", "tipo_tarifa", "valor", "activo")
    list_filter = ("tipo_vehiculo", "tipo_tarifa", "activo")


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ("id", "cliente", "vehiculo", "espacio", "entrada", "salida", "precio", "estado")
    list_filter = ("estado", "entrada", "espacio__tipo")
    search_fields = ("vehiculo__placa", "cliente__usuario__email", "cliente__documento")
    list_select_related = ("cliente__usuario", "vehiculo", "espacio")
    readonly_fields = ("creada",)
