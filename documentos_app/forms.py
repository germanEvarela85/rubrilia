
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Documento


class DocumentoForm(forms.ModelForm):

    class Meta:
        model = Documento

        fields = [
            "nombre",
            "archivo"
        ]

        labels = {
            "nombre": "Nombre del documento",
            "archivo": "Seleccionar archivo PDF"
        }

        widgets = {
            "nombre": forms.TextInput(
                attrs={
                    "placeholder": "Ejemplo: Manual de empleados"
                }
            ),
            "archivo": forms.ClearableFileInput(
                attrs={
                    "accept": ".pdf,application/pdf"
                }
            )
        }

    def clean_archivo(self):

        archivo = self.cleaned_data["archivo"]

        if not archivo.name.lower().endswith(".pdf"):
            raise forms.ValidationError(
                "Solamente se permiten archivos PDF."
            )

        if archivo.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                "El archivo no puede superar los 10 MB."
            )

        posicion = archivo.tell()
        archivo.seek(0)

        encabezado = archivo.read(5)

        archivo.seek(posicion)

        if encabezado != b"%PDF-":
            raise forms.ValidationError(
                "El archivo no parece ser un PDF válido."
            )

        return archivo


class RegistroUsuarioForm(UserCreationForm):

    class Meta(UserCreationForm.Meta):
        fields = (
            "username",
            "password1",
            "password2"
        )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["username"].label = "Nombre de usuario"

        self.fields["password1"].label = "Contraseña"

        self.fields["password2"].label = "Confirmar contraseña"


class CompartirDocumentoForm(forms.Form):

    nombre_usuario = forms.CharField(
        max_length=150,
        label="Usuario con quien compartir",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Ejemplo: usuario_demo"
            }
        )
    )

    def __init__(self, *args, usuario_actual=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.usuario_actual = usuario_actual

    def clean_nombre_usuario(self):

        nombre = self.cleaned_data["nombre_usuario"].strip()

        Usuario = get_user_model()

        try:
            usuario = Usuario.objects.get(
                username=nombre
            )

        except Usuario.DoesNotExist:
            raise forms.ValidationError(
                "No existe un usuario con ese nombre."
            )

        if self.usuario_actual and usuario.pk == self.usuario_actual.pk:
            raise forms.ValidationError(
                "No necesitás compartir un documento con vos mismo."
            )

        return usuario
