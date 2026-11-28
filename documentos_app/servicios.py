
from django.db import transaction
from django.utils import timezone

from lector_pdf import leer_pdf
from fragmentador import dividir_en_fragmentos
from buscador_semantico import preparar_fragmentos

from .models import Documento, FragmentoDocumento


def preparar_documento(documento):
    """
    Lee un PDF, genera fragmentos,
    calcula embeddings con Ollama
    y guarda los resultados en SQLite.

    Actualiza el estado y registra
    la finalización del procesamiento.
    """

    # 1. Marcar el documento como procesando
    documento.estado = (
        Documento.EstadoProcesamiento.PROCESANDO
    )

    # Limpiar la fecha de finalización anterior
    # por si se está reintentando el procesamiento.
    documento.fin_procesamiento = None

    documento.save(
        update_fields=[
            "estado",
            "fin_procesamiento"
        ]
    )

    try:

        # 2. Obtener la ruta del PDF
        ruta_pdf = documento.archivo.path

        # 3. Extraer el texto
        paginas = leer_pdf(ruta_pdf)

        if not paginas:
            raise ValueError(
                "No se pudieron extraer páginas del documento."
            )

        # 4. Dividir el texto en fragmentos
        fragmentos = dividir_en_fragmentos(
            paginas,
            tamano=500,
            superposicion=100
        )

        if not fragmentos:
            raise ValueError(
                "El documento no contiene texto para procesar."
            )

        # 5. Generar embeddings con Ollama
        fragmentos_preparados = preparar_fragmentos(
            fragmentos
        )

        if not fragmentos_preparados:
            raise ValueError(
                "No se pudieron generar los embeddings."
            )

        # 6. Preparar los registros de SQLite
        registros = []

        for fragmento in fragmentos_preparados:

            registros.append(
                FragmentoDocumento(
                    documento=documento,
                    pagina=fragmento["pagina"],
                    texto=fragmento["texto"],
                    embedding=fragmento["embedding"]
                )
            )

        # 7. Guardar resultados de forma segura
        with transaction.atomic():

            # Eliminar fragmentos anteriores
            FragmentoDocumento.objects.filter(
                documento=documento
            ).delete()

            # Guardar los nuevos fragmentos
            FragmentoDocumento.objects.bulk_create(
                registros
            )

            # 8. Marcar como procesado
            documento.procesado = True

            documento.estado = (
                Documento.EstadoProcesamiento.PROCESADO
            )

            # Registrar cuándo terminó correctamente
            documento.fin_procesamiento = timezone.now()

            documento.save(
                update_fields=[
                    "procesado",
                    "estado",
                    "fin_procesamiento"
                ]
            )

        # 9. Devolver el resumen
        return {
            "total_paginas": len(paginas),
            "total_fragmentos": len(registros),
            "fragmentos": fragmentos_preparados
        }

    except Exception:

        # Si falla el procesamiento,
        # registrar el error en SQLite.
        documento.estado = (
            Documento.EstadoProcesamiento.ERROR
        )

        # Registrar cuándo terminó con error
        documento.fin_procesamiento = timezone.now()

        documento.save(
            update_fields=[
                "estado",
                "fin_procesamiento"
            ]
        )

        # Propagar el error para que
        # el trabajador pueda registrarlo.
        raise
