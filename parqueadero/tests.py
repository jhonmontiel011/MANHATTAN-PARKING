from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import RegistroForm
from .models import Cliente, Espacio, Reserva, Tarifa, Vehiculo


class AuthInputLengthTests(TestCase):
    def test_auth_pages_show_age_notice_and_inline_error_containers(self):
        register_response = self.client.get(reverse("register"))
        login_response = self.client.get(reverse("login"))

        self.assertContains(register_response, "Solo se aceptan personas mayores de 16 años.")
        self.assertContains(register_response, 'class="field-error js-field-error"')
        self.assertContains(login_response, "Solo se aceptan personas mayores de 16 años.")
        self.assertContains(login_response, 'class="field-error js-field-error"')
        self.assertContains(login_response, 'data-theme-toggle')

    def registration_data(self):
        return {
            "nombres": "Ana",
            "apellidos": "Pérez",
            "documento": "123456",
            "telefono": "3001234567",
            "email": "ana@example.com",
            "password": "MyUniquePass!2026",
            "confirmar": "MyUniquePass!2026",
        }

    def test_registration_rejects_fields_below_minimum_lengths(self):
        data = self.registration_data()
        data.update({
            "nombres": "A",
            "apellidos": "B",
            "documento": "1234",
            "telefono": "123456",
            "email": "a@b.c",
            "password": "x" * 9,
            "confirmar": "x" * 9,
        })
        form = RegistroForm(data=data)

        self.assertFalse(form.is_valid())
        for field in ("nombres", "apellidos", "documento", "telefono", "email", "password", "confirmar"):
            with self.subTest(field=field):
                self.assertIn(field, form.errors)

    def test_registration_rejects_fields_above_maximum_lengths(self):
        data = self.registration_data()
        data.update({
            "nombres": "A" * 31,
            "apellidos": "B" * 31,
            "documento": "D" * 16,
            "telefono": "1" * 13,
            "email": f"{'a' * 29}@example.com",
            "password": "x" * 65,
            "confirmar": "x" * 65,
        })
        form = RegistroForm(data=data)

        self.assertFalse(form.is_valid())
        for field in ("nombres", "apellidos", "documento", "telefono", "email", "password", "confirmar"):
            with self.subTest(field=field):
                self.assertIn(field, form.errors)

    def test_registration_document_and_phone_only_accept_digits(self):
        for field in ("documento", "telefono"):
            data = self.registration_data()
            data[field] += "A"
            form = RegistroForm(data=data)

            with self.subTest(field=field):
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)
                self.assertIn("solo puede contener números", str(form.errors[field]))

    def test_registration_still_accepts_normal_email_address(self):
        form = RegistroForm(data=self.registration_data())

        self.assertTrue(form.is_valid(), form.errors)

    def test_login_rejects_non_staff_fields_outside_length_limits(self):
        User.objects.create_user(
            username="member@example.com",
            email="member@example.com",
            password="ValidPass123",
        )
        cases = [
            ("a@b.c", "ValidPass123"),
            ("a" * 41, "ValidPass123"),
            ("member@example.com", "short123"),
            ("member@example.com", "x" * 65),
        ]
        for identifier, password in cases:
            with self.subTest(identifier_length=len(identifier), password_length=len(password)):
                response = self.client.post(
                    reverse("login"),
                    {"identifier": identifier, "password": password},
                )
                self.assertContains(response, "Correo o contraseña incorrectos.")

    def test_staff_login_accepts_short_username_and_password(self):
        User.objects.create_user(
            username="staff-test",
            password="1234",
            is_staff=True,
        )

        response = self.client.post(
            reverse("login"),
            {"identifier": "staff-test", "password": "1234"},
        )

        self.assertRedirects(response, reverse("admin_dashboard"))

    def test_regular_user_can_login_with_email_within_limits(self):
        user = User.objects.create_user(
            username="member@example.com",
            email="member@example.com",
            password="ValidPass123",
        )
        Cliente.objects.create(
            usuario=user,
            documento="DOC-123",
            telefono="3001234567",
        )

        response = self.client.post(
            reverse("login"),
            {"identifier": "member@example.com", "password": "ValidPass123"},
        )

        self.assertRedirects(response, reverse("client_dashboard"))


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

    def test_admin_can_add_vehicle_to_a_client(self):
        response = self.client.post(
            reverse("admin_vehicles"),
            {
                "cliente": self.customer.pk,
                "tipo": Vehiculo.MOTO,
                "placa": "MOTO789",
                "marca": "Honda",
                "modelo": "CB",
                "color": "Negro",
            },
        )

        self.assertRedirects(response, reverse("admin_vehicles"))
        vehicle = Vehiculo.objects.get(placa="MOTO789")
        self.assertEqual(vehicle.cliente, self.customer)

    def test_non_staff_user_cannot_add_vehicle_from_admin_panel(self):
        user = User.objects.create_user(
            username="regular@example.com",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse("admin_vehicles"),
            {
                "cliente": self.customer.pk,
                "tipo": Vehiculo.MOTO,
                "placa": "MOTO789",
                "marca": "Honda",
                "modelo": "CB",
                "color": "Negro",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Vehiculo.objects.filter(placa="MOTO789").exists())

    def test_admin_can_create_reservation_for_a_client(self):
        Tarifa.objects.create(
            tipo_vehiculo=Vehiculo.AUTO,
            tipo_tarifa=Tarifa.HORA,
            valor=Decimal("120.00"),
        )
        start = timezone.localtime(
            timezone.now() + timedelta(days=1)
        ).replace(second=0, microsecond=0)

        response = self.client.post(
            reverse("admin_reservations"),
            {
                "cliente": self.customer.pk,
                "vehiculo": self.vehicle.pk,
                "espacio": self.space.pk,
                "entrada": start.strftime("%Y-%m-%dT%H:%M"),
                "salida": (start + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"),
            },
        )

        self.assertRedirects(response, reverse("admin_reservations"))
        reservation = Reserva.objects.get(cliente=self.customer)
        self.assertEqual(reservation.vehiculo, self.vehicle)
        self.assertEqual(reservation.precio, Decimal("240.00"))

    def test_admin_cannot_create_reservation_using_another_clients_vehicle(self):
        other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="test-password",
        )
        other_customer = Cliente.objects.create(
            usuario=other_user,
            documento="654321",
            telefono="3001234568",
        )
        other_vehicle = Vehiculo.objects.create(
            cliente=other_customer,
            tipo=Vehiculo.AUTO,
            placa="XYZ987",
            marca="Test",
            modelo="Other",
            color="Rojo",
        )
        start = timezone.localtime(
            timezone.now() + timedelta(days=1)
        ).replace(second=0, microsecond=0)

        response = self.client.post(
            reverse("admin_reservations"),
            {
                "cliente": self.customer.pk,
                "vehiculo": other_vehicle.pk,
                "espacio": self.space.pk,
                "entrada": start.strftime("%Y-%m-%dT%H:%M"),
                "salida": (start + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "El vehículo no pertenece al cliente seleccionado.")
        self.assertFalse(Reserva.objects.exists())

    def test_admin_cancels_reservation_without_deleting_history(self):
        reservation = self.create_reservation()

        response = self.client.post(
            reverse("update_reservation_status", args=[reservation.pk]),
            {"estado": Reserva.CANCELADA},
        )

        self.assertRedirects(response, reverse("admin_reservations"))
        reservation.refresh_from_db()
        self.assertEqual(reservation.estado, Reserva.CANCELADA)
        self.assertTrue(Reserva.objects.filter(pk=reservation.pk).exists())


class FooterContactTests(TestCase):
    def test_footer_shows_location_links_social_media_and_whatsapp(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, "Parque de Bello, Bello, Antioquia")
        self.assertContains(response, "9F22%2B349")
        self.assertContains(response, 'href="https://wa.me/573002275371?text=')
        self.assertContains(response, "https://www.instagram.com/jhxn_m7/")
        self.assertContains(response, "https://www.tiktok.com/@jhon.montiell")
        self.assertContains(response, 'aria-label="Enlaces rápidos"')
        self.assertContains(response, 'href="/reservar/"')


class GlobeLocationTests(TestCase):
    def test_home_page_has_clickable_globe_and_lazy_location_map(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, "Globo terráqueo 3D")
        self.assertContains(response, 'data-globe-trigger')
        self.assertContains(response, "Parque+de+Bello%2C+9F22%2B349")
        self.assertContains(response, 'data-globe-reset')
        self.assertNotContains(response, "Pantera Rosa al volante neón.png")
