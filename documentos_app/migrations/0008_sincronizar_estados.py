
from django.db import migrations


def sincronizar_estados(apps, schema_editor):
    """
    Actualiza el estado de los documentos existentes
    según el campo procesado que ya utilizábamos.
    """

    Documento = apps.get_model(
        "documentos_app",
        "Documento"
    )

    # Documentos que ya tienen embeddings.
    Documento.objects.filter(
        procesado=True
    ).update(
        estado="procesado"
    )

    # Documentos todavía pendientes.
    Documento.objects.filter(
        procesado=False
    ).update(
        estado="pendiente"
    )


class Migration(migrations.Migration):

    dependencies = [
        ("documentos_app", "0007_documento_estado"),
    ]

    operations = [
        migrations.RunPython(
            sincronizar_estados,
            migrations.RunPython.noop
        ),
    ]
