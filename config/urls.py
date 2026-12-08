from django.contrib import admin
from django.urls import path
from parqueadero import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("registro/", views.register, name="register"),
    path("logout/", views.logout_view, name="logout"),

    # Área privada del cliente
    path("cliente/", views.client_dashboard, name="client_dashboard"),
    path("vehiculos/", views.vehicles, name="vehicles"),
    path("reservar/", views.reserve, name="reserve"),
    path("mis-reservas/", views.my_reservations, name="my_reservations"),
    path("cancelar/<int:pk>/", views.cancel_reservation, name="cancel_reservation"),

    # Panel privado del propietario
    path("dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/clientes/", views.admin_customers, name="admin_customers"),
    path("dashboard/vehiculos/", views.admin_vehicles, name="admin_vehicles"),
    path("dashboard/reservas/", views.admin_reservations, name="admin_reservations"),
    path("dashboard/reservas/<int:pk>/estado/", views.update_reservation_status, name="update_reservation_status"),
    path("dashboard/reservas/<int:pk>/pago/", views.confirm_reservation_payment, name="confirm_reservation_payment"),
    path("espacios/", views.spaces, name="spaces"),
    path("espacios/<int:pk>/actualizar/", views.update_space, name="update_space"),
    path("precios/", views.prices, name="prices"),
]
