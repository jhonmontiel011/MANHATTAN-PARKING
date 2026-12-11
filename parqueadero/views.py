from datetime import datetime, time, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import transaction, IntegrityError
from django.db.models import Q, Sum, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    AdminReservaForm,
    AdminVehiculoForm,
    RegistroForm,
    VehiculoForm,
    ReservaForm,
)
from .models import Cliente, Vehiculo, Espacio, Tarifa, Reserva


def home(request):
    tarifas = Tarifa.objects.filter(activo=True).order_by("tipo_vehiculo", "tipo_tarifa")
    espacios = Espacio.objects.filter(activo=True)
    return render(request, "home.html", {
        "tarifas": tarifas,
        "motos": espacios.filter(tipo=Vehiculo.MOTO),
        "autos": espacios.filter(tipo=Vehiculo.AUTO),
    })


def login_view(request):
    if request.user.is_authenticated:
        return redirect("admin_dashboard" if request.user.is_staff else "client_dashboard")
    if request.method == "POST":
        identifier = request.POST.get("identifier", "").strip()
        password = request.POST.get("password", "")
        admin_candidate = (
            User.objects.filter(username__iexact=identifier).only("is_staff").first()
            if identifier
            else None
        )
        is_staff_login = bool(admin_candidate and admin_candidate.is_staff)
        within_client_limits = (
            6 <= len(identifier) <= 40 and 10 <= len(password) <= 64
        )
        if not is_staff_login and not within_client_limits:
            messages.error(request, "Correo o contraseña incorrectos.")
            return render(request, "login.html", {
                "identifier": identifier,
                "login_error": True,
            })
        else:
            user = authenticate(request, username=identifier, password=password)
            if user is not None and (user.is_staff or within_client_limits):
                login(request, user)
                return redirect("admin_dashboard" if user.is_staff else "client_dashboard")
            messages.error(request, "Correo o contraseña incorrectos.")
            return render(request, "login.html", {
                "identifier": identifier,
                "login_error": True,
            })
    return render(request, "login.html")


def register(request):
    if request.user.is_authenticated:
        return redirect("admin_dashboard" if request.user.is_staff else "client_dashboard")
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.create_user(
            username=form.cleaned_data["email"],
            email=form.cleaned_data["email"],
            password=form.cleaned_data["password"],
            first_name=form.cleaned_data["nombres"],
            last_name=form.cleaned_data["apellidos"],
        )
        Cliente.objects.create(
            usuario=user,
            documento=form.cleaned_data["documento"],
            telefono=form.cleaned_data["telefono"],
        )
        messages.success(request, "Cuenta creada correctamente. Ahora puedes iniciar sesión.")
        return redirect("login")
    return render(request, "register.html", {"form": form})


@login_required
@require_POST
def logout_view(request):
    logout(request)
    return redirect("home")


def client_required(view):
    def is_client(user):
        return user.is_authenticated and not user.is_staff and hasattr(user, "cliente")
    return login_required(user_passes_test(is_client)(view))


def staff_required(view):
    def is_owner(user):
        return user.is_authenticated and user.is_staff
    return login_required(user_passes_test(is_owner)(view))


@client_required
def client_dashboard(request):
    client = request.user.cliente
    return render(request, "client/dashboard.html", {
        "cliente": client,
        "vehiculos": client.vehiculos.all(),
        "reservas": client.reservas.select_related("vehiculo", "espacio").all()[:5],
        "reservas_activas": client.reservas.exclude(estado__in=[Reserva.CANCELADA, Reserva.FINALIZADA]).count(),
    })


@client_required
def vehicles(request):
    client = request.user.cliente
    form = VehiculoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        vehicle = form.save(commit=False)
        vehicle.cliente = client
        try:
            vehicle.save()
            messages.success(request, "Vehículo registrado correctamente.")
            return redirect("vehicles")
        except IntegrityError:
            form.add_error("placa", "Ya existe un vehículo registrado con esa placa.")
    return render(request, "client/vehicles.html", {"form": form, "vehiculos": client.vehiculos.all()})


def _save_reservation(form, client):
    reservation = form.save(commit=False)
    reservation.cliente = client
    if reservation.vehiculo.cliente_id != client.id:
        raise PermissionDenied
    if reservation.vehiculo.tipo != reservation.espacio.tipo:
        form.add_error("espacio", "El espacio no corresponde al tipo de vehículo.")
    elif reservation.salida <= reservation.entrada:
        form.add_error("salida", "La salida debe ser posterior a la entrada.")
    elif reservation.entrada < timezone.now():
        form.add_error("entrada", "La entrada no puede estar en el pasado.")
    else:
        # Lock the selected space while checking for overlapping reservations.
        Espacio.objects.select_for_update().get(pk=reservation.espacio_id)
        conflict = Reserva.objects.filter(espacio=reservation.espacio).exclude(
            estado=Reserva.CANCELADA
        ).filter(entrada__lt=reservation.salida, salida__gt=reservation.entrada).exists()
        if conflict:
            form.add_error("espacio", "Ese espacio ya está reservado en ese horario.")
        else:
            tariff = Tarifa.objects.filter(
                tipo_vehiculo=reservation.vehiculo.tipo,
                tipo_tarifa=Tarifa.HORA,
                activo=True,
            ).first()
            if not tariff:
                form.add_error(None, "No existe una tarifa por hora configurada.")
            else:
                hours = max(Decimal("1"), Decimal(str(
                    (reservation.salida - reservation.entrada).total_seconds() / 3600
                )))
                reservation.precio = (tariff.valor * hours).quantize(Decimal("0.01"))
                reservation.estado = Reserva.PENDIENTE
                reservation.save()
                return True
    return False


@client_required
@transaction.atomic
def reserve(request):
    client = request.user.cliente
    form = ReservaForm(request.POST or None)
    form.fields["vehiculo"].queryset = client.vehiculos.all()
    form.fields["espacio"].queryset = Espacio.objects.filter(activo=True, estado=Espacio.DISPONIBLE)

    if request.method == "POST" and form.is_valid():
        if _save_reservation(form, client):
            messages.success(request, "Reserva realizada correctamente.")
            return redirect("my_reservations")
    return render(request, "client/reserve.html", {"form": form})


@client_required
def my_reservations(request):
    reservations = request.user.cliente.reservas.select_related("vehiculo", "espacio").all()
    return render(request, "client/reservations.html", {"reservas": reservations})


@client_required
@require_POST
def cancel_reservation(request, pk):
    reservation = get_object_or_404(Reserva, pk=pk, cliente=request.user.cliente)
    if reservation.estado in [Reserva.PENDIENTE, Reserva.CONFIRMADA]:
        reservation.estado = Reserva.CANCELADA
        reservation.save(update_fields=["estado"])
        messages.success(request, "Reserva cancelada correctamente.")
    else:
        messages.warning(request, "Esta reserva ya no se puede cancelar.")
    return redirect("my_reservations")


# ------------------------- PANEL PRIVADO DEL PROPIETARIO -------------------------

@staff_required
def admin_dashboard(request):
    today = timezone.localdate()
    current_timezone = timezone.get_current_timezone()
    day_start = timezone.make_aware(datetime.combine(today, time.min), current_timezone)
    next_day = timezone.make_aware(
        datetime.combine(today + timedelta(days=1), time.min),
        current_timezone,
    )
    active_reservations = Reserva.objects.exclude(estado__in=[Reserva.CANCELADA, Reserva.FINALIZADA])
    income_today = Reserva.objects.filter(
        fecha_pago__gte=day_start,
        fecha_pago__lt=next_day,
        pago_confirmado=True,
    ).aggregate(total=Sum("precio"))["total"] or Decimal("0.00")
    recent = Reserva.objects.select_related(
        "cliente__usuario", "vehiculo", "espacio"
    ).order_by("-creada")[:8]
    spaces_total = Espacio.objects.filter(activo=True).count()
    occupied = Espacio.objects.filter(activo=True, estado=Espacio.OCUPADO).count()
    return render(request, "adminpanel/dashboard.html", {
        "clientes": Cliente.objects.count(),
        "vehiculos": Vehiculo.objects.count(),
        "motos": Vehiculo.objects.filter(tipo=Vehiculo.MOTO).count(),
        "autos": Vehiculo.objects.filter(tipo=Vehiculo.AUTO).count(),
        "disponibles": Espacio.objects.filter(estado=Espacio.DISPONIBLE, activo=True).count(),
        "ocupados": occupied,
        "reservas": active_reservations.count(),
        "hoy": Reserva.objects.filter(
            entrada__gte=day_start,
            entrada__lt=next_day,
        ).exclude(estado=Reserva.CANCELADA).count(),
        "ingresos_hoy": income_today,
        "espacios_total": spaces_total,
        "ocupacion": round((occupied / spaces_total) * 100) if spaces_total else 0,
        "recent": recent,
    })


@staff_required
def admin_customers(request):
    query = request.GET.get("q", "").strip()
    customers = Cliente.objects.select_related("usuario").annotate(
        total_vehiculos=Count("vehiculos", distinct=True),
        total_reservas=Count("reservas", distinct=True),
    )
    if query:
        customers = customers.filter(
            Q(usuario__first_name__icontains=query)
            | Q(usuario__last_name__icontains=query)
            | Q(usuario__email__icontains=query)
            | Q(documento__icontains=query)
            | Q(telefono__icontains=query)
        )
    return render(request, "adminpanel/customers.html", {"clientes": customers, "q": query})


@staff_required
def admin_vehicles(request):
    query = request.GET.get("q", "").strip()
    form = AdminVehiculoForm(
        request.POST if request.method == "POST" else None
    )
    if request.method == "POST" and form.is_valid():
        vehicle = form.save(commit=False)
        try:
            vehicle.save()
            messages.success(request, "Vehículo registrado para el cliente.")
            return redirect("admin_vehicles")
        except IntegrityError:
            form.add_error("placa", "Ya existe un vehículo registrado con esa placa.")

    vehicles_qs = Vehiculo.objects.select_related("cliente__usuario").all()
    if query:
        vehicles_qs = vehicles_qs.filter(
            Q(placa__icontains=query) | Q(marca__icontains=query)
            | Q(modelo__icontains=query) | Q(cliente__usuario__first_name__icontains=query)
            | Q(cliente__usuario__last_name__icontains=query)
        )
    return render(request, "adminpanel/vehicles.html", {
        "vehiculos": vehicles_qs,
        "q": query,
        "form": form,
    })


@staff_required
@transaction.atomic
def admin_reservations(request):
    query = request.GET.get("q", "").strip()
    status = request.GET.get("estado", "")
    form = AdminReservaForm(
        request.POST if request.method == "POST" else None
    )
    if request.method == "POST" and form.is_valid():
        client = form.cleaned_data["cliente"]
        if _save_reservation(form, client):
            messages.success(
                request,
                f"Reserva creada para {client.usuario.get_full_name() or client.usuario.username}.",
            )
            return redirect("admin_reservations")

    reservations = Reserva.objects.select_related(
        "cliente__usuario", "vehiculo", "espacio"
    ).all()
    if query:
        reservations = reservations.filter(
            Q(vehiculo__placa__icontains=query)
            | Q(cliente__usuario__first_name__icontains=query)
            | Q(cliente__usuario__last_name__icontains=query)
            | Q(cliente__usuario__email__icontains=query)
        )
    valid_states = {value for value, _label in Reserva.ESTADOS}
    if status in valid_states:
        reservations = reservations.filter(estado=status)
    return render(request, "adminpanel/reservations.html", {
        "reservas": reservations,
        "q": query,
        "estado_filtro": status,
        "estados": Reserva.ESTADOS,
        "form": form,
        "clientes": form.fields["cliente"].queryset,
        "selected_vehicle_id": request.POST.get("vehiculo", ""),
    })


@staff_required
@require_POST
def update_reservation_status(request, pk):
    reservation = get_object_or_404(Reserva, pk=pk)
    new_status = request.POST.get("estado", "")
    valid_states = {value for value, _label in Reserva.ESTADOS}
    if new_status not in valid_states:
        messages.error(request, "El estado seleccionado no es válido.")
    else:
        reservation.estado = new_status
        reservation.save(update_fields=["estado"])
        messages.success(request, f"La reserva #{reservation.pk} se actualizó correctamente.")
    return redirect("admin_reservations")


@staff_required
@require_POST
@transaction.atomic
def confirm_reservation_payment(request, pk):
    reservation = get_object_or_404(Reserva.objects.select_for_update(), pk=pk)
    if reservation.estado == Reserva.CANCELADA:
        messages.error(request, "No se puede confirmar el pago de una reserva cancelada.")
    elif reservation.pago_confirmado:
        messages.info(request, f"El pago de la reserva #{reservation.pk} ya estaba confirmado.")
    else:
        reservation.pago_confirmado = True
        reservation.fecha_pago = timezone.now()
        reservation.save(update_fields=["pago_confirmado", "fecha_pago"])
        messages.success(request, f"El pago de la reserva #{reservation.pk} fue confirmado.")
    return redirect("admin_reservations")


@staff_required
def spaces(request):
    if request.method == "POST":
        code = request.POST.get("codigo", "").strip().upper()
        kind = request.POST.get("tipo", "")
        if not code or kind not in {Vehiculo.MOTO, Vehiculo.AUTO}:
            messages.error(request, "Ingresa un código y un tipo de espacio válido.")
        else:
            try:
                Espacio.objects.create(codigo=code, tipo=kind)
                messages.success(request, "Espacio creado correctamente.")
            except IntegrityError:
                messages.error(request, "Ya existe un espacio con ese código.")
        return redirect("spaces")
    return render(request, "adminpanel/spaces.html", {"espacios": Espacio.objects.all().order_by("tipo", "codigo"), "estados_espacio": Espacio.ESTADOS})


@staff_required
@require_POST
def update_space(request, pk):
    space = get_object_or_404(Espacio, pk=pk)
    state = request.POST.get("estado", "")
    valid_states = {value for value, _label in Espacio.ESTADOS}
    if state not in valid_states:
        messages.error(request, "El estado seleccionado no es válido.")
    else:
        space.estado = state
        space.activo = request.POST.get("activo") == "on"
        space.save(update_fields=["estado", "activo"])
        messages.success(request, f"El espacio {space.codigo} fue actualizado.")
    return redirect("spaces")


@staff_required
def prices(request):
    if request.method == "POST":
        kind = request.POST.get("tipo", "")
        tariff_type = request.POST.get("tarifa", "")
        raw_value = request.POST.get("valor", "")
        valid_kinds = {value for value, _label in Vehiculo.TIPOS}
        valid_tariffs = {value for value, _label in Tarifa.TIPOS}
        try:
            value = Decimal(raw_value)
            if kind not in valid_kinds or tariff_type not in valid_tariffs or value < 0:
                raise ValueError
            Tarifa.objects.update_or_create(
                tipo_vehiculo=kind,
                tipo_tarifa=tariff_type,
                defaults={"valor": value, "activo": True},
            )
            messages.success(request, "Tarifa guardada correctamente.")
        except (InvalidOperation, ValueError):
            messages.error(request, "Revisa el tipo de vehículo, la tarifa y el valor ingresado.")
        return redirect("prices")
    return render(request, "adminpanel/prices.html", {"tarifas": Tarifa.objects.all().order_by("tipo_vehiculo", "tipo_tarifa")})
