from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Cliente, Espacio, Reserva, Vehiculo


class ReservationPaymentTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="owner@example.com",
            password="test-password",
            is_staff=True,
        )
        self.client.force_login(self.admin)
        user = User.objects.create_user(
            username="client@example.com",
            email="client@example.com",
            password="test-password",
        )
        self.customer = Cliente.objects.create(
            usuario=user,
            documento="123456",
            telefono="3001234567",
        )
        self.vehicle = Vehiculo.objects.create(
            cliente=self.customer,
            tipo=Vehiculo.AUTO,
            placa="ABC123",
            marca="Test",
            modelo="Car",
            color="Azul",
        )
        self.space = Espacio.objects.create(
            codigo="A1",
            tipo=Vehiculo.AUTO,
        )

    def create_reservation(self, **overrides):
        now = timezone.now()
        values = {
            "cliente": self.customer,
            "vehiculo": self.vehicle,
            "espacio": self.space,
            "entrada": now,
            "salida": now + timedelta(hours=1),
            "precio": Decimal("120.00"),
        }
        values.update(overrides)
        return Reserva.objects.create(**values)

    def test_confirming_payment_records_it_and_dashboard_counts_payments_from_today(self):
        reservation = self.create_reservation()
        self.create_reservation(
            precio=Decimal("75.00"),
            pago_confirmado=True,
            fecha_pago=timezone.now() - timedelta(days=2),
        )

        dashboard_url = reverse("admin_dashboard")
        self.assertEqual(self.client.get(dashboard_url).context["ingresos_hoy"], Decimal("0.00"))
        reservations_url = reverse("admin_reservations")
        self.assertContains(self.client.get(reservations_url), "Confirmar")

        payment_url = reverse("confirm_reservation_payment", args=[reservation.pk])
        response = self.client.post(payment_url)
        self.assertRedirects(response, reverse("admin_reservations"))

        reservation.refresh_from_db()
        self.assertTrue(reservation.pago_confirmado)
        self.assertIsNotNone(reservation.fecha_pago)
        self.assertContains(self.client.get(reservations_url), "Pagado")
        self.assertEqual(self.client.get(dashboard_url).context["ingresos_hoy"], Decimal("120.00"))

        confirmed_at = reservation.fecha_pago
        self.client.post(payment_url)
        reservation.refresh_from_db()
        self.assertEqual(reservation.fecha_pago, confirmed_at)
        self.assertEqual(self.client.get(dashboard_url).context["ingresos_hoy"], Decimal("120.00"))

    def test_cancelled_reservation_cannot_be_marked_as_paid(self):
        reservation = self.create_reservation(estado=Reserva.CANCELADA)

        self.client.post(reverse("confirm_reservation_payment", args=[reservation.pk]))

        reservation.refresh_from_db()
        self.assertFalse(reservation.pago_confirmado)
        self.assertIsNone(reservation.fecha_pago)
