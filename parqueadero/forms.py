import re

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import Cliente, Vehiculo, Reserva


class RegistroForm(forms.Form):
    nombres = forms.CharField(min_length=2, max_length=30, label="Nombres", widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "given-name"}))
    apellidos = forms.CharField(min_length=2, max_length=30, label="Apellidos", widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "family-name"}))
    documento = forms.CharField(min_length=5, max_length=15, label="Documento", widget=forms.TextInput(attrs={"class": "form-control"}))
    telefono = forms.CharField(min_length=7, max_length=12, label="Teléfono", widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "tel"}))
    email = forms.EmailField(min_length=6, max_length=40, label="Correo electrónico", widget=forms.EmailInput(attrs={"class": "form-control", "autocomplete": "email"}))
    password = forms.CharField(min_length=10, max_length=64, label="Contraseña", widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}))
    confirmar = forms.CharField(min_length=10, max_length=64, label="Confirmar contraseña", widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}))

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username__iexact=email).exists() or User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Ese correo ya está registrado.")
        return email

    def clean_documento(self):
        documento = self.cleaned_data["documento"].strip()
        if not re.fullmatch(r"[0-9]+", documento):
            raise ValidationError("El documento solo puede contener números.")
        if Cliente.objects.filter(documento=documento).exists():
            raise ValidationError("Ese documento ya está registrado.")
        return documento

    def clean_telefono(self):
        telefono = self.cleaned_data["telefono"].strip()
        if not re.fullmatch(r"[0-9]+", telefono):
            raise ValidationError("El teléfono solo puede contener números.")
        return telefono

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        confirm = cleaned.get("confirmar")
        if password and confirm and password != confirm:
            self.add_error("confirmar", "Las contraseñas no coinciden.")
        if password:
            try:
                password_validation.validate_password(password)
            except ValidationError as error:
                self.add_error("password", error)
        return cleaned


class VehiculoForm(forms.ModelForm):
    class Meta:
        model = Vehiculo
        fields = ["tipo", "placa", "marca", "modelo", "color"]
        labels = {"tipo": "Tipo de vehículo", "placa": "Placa", "marca": "Marca", "modelo": "Modelo", "color": "Color"}
        widgets = {
            "tipo": forms.Select(attrs={"class": "form-select"}),
            "placa": forms.TextInput(attrs={"class": "form-control", "style": "text-transform:uppercase", "placeholder": "ABC123"}),
            "marca": forms.TextInput(attrs={"class": "form-control"}),
            "modelo": forms.TextInput(attrs={"class": "form-control"}),
            "color": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_placa(self):
        return self.cleaned_data["placa"].strip().upper().replace(" ", "")


class ReservaForm(forms.ModelForm):
    class Meta:
        model = Reserva
        fields = ["vehiculo", "espacio", "entrada", "salida"]
        labels = {"vehiculo": "Vehículo", "espacio": "Espacio", "entrada": "Fecha y hora de entrada", "salida": "Fecha y hora de salida"}
        widgets = {
            "vehiculo": forms.Select(attrs={"class": "form-select"}),
            "espacio": forms.Select(attrs={"class": "form-select"}),
            "entrada": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}, format="%Y-%m-%dT%H:%M"),
            "salida": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}, format="%Y-%m-%dT%H:%M"),
        }
