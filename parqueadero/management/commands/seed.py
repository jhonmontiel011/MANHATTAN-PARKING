from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils.crypto import get_random_string

from parqueadero.models import Espacio, Tarifa


class Command(BaseCommand):
    help = "Carga espacios, tarifas y una cuenta inicial de propietario para desarrollo."

    def handle(self, *args, **kwargs):
        username = "propietario@parkeo.local"
        owner, created = User.objects.get_or_create(
            username=username,
            defaults={"email": username, "is_staff": True, "is_superuser": False},
        )
        owner.email = username
        owner.is_staff = True
        owner.is_superuser = False
        if created:
            temporary_password = get_random_string(18)
            owner.set_password(temporary_password)
            self.stdout.write(self.style.WARNING(
                f"Cuenta inicial del propietario: {username}\nContraseña temporal: {temporary_password}\nGuárdala y cámbiala después del primer inicio de sesión."
            ))
        owner.save()

        for i in range(1, 6):
            Espacio.objects.get_or_create(codigo=f"M-{i:02d}", defaults={"tipo": "MOTO"})
        for i in range(1, 6):
            Espacio.objects.get_or_create(codigo=f"A-{i:02d}", defaults={"tipo": "AUTO"})

        values = {
            ("MOTO", "HORA"): 3000,
            ("MOTO", "MEDIA"): 10000,
            ("MOTO", "JORNADA"): 15000,
            ("MOTO", "MENSUAL"): 180000,
            ("AUTO", "HORA"): 5000,
            ("AUTO", "MEDIA"): 18000,
            ("AUTO", "JORNADA"): 25000,
            ("AUTO", "MENSUAL"): 300000,
        }
        for (vehicle_type, tariff_type), value in values.items():
            Tarifa.objects.get_or_create(
                tipo_vehiculo=vehicle_type,
                tipo_tarifa=tariff_type,
                defaults={"valor": value, "activo": True},
            )
        self.stdout.write(self.style.SUCCESS("Espacios y tarifas de ejemplo verificados."))
