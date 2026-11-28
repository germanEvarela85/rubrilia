
from django.contrib import admin
from .models import Documento


@admin.register(Documento)
class DocumentoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nombre",
        "fecha_subida",
        "procesado",
    )

    list_filter = ("procesado", "fecha_subida")

    search_fields = ("nombre",)

    readonly_fields = ("fecha_subida",)
