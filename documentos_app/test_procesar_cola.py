
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from .models import Documento


class PruebasProcesamientoCola(TestCase):

    def setUp(self):

        self.documento = Documento.objects.create(
            nombre="DOCUMENTO DE PRUEBA",
            archivo="documentos/prueba_temporal.pdf",
            procesado=False,
            estado=Documento.EstadoProcesamiento.EN_COLA
        )

    def test_procesar_una_sola_vez(self):
        """
        Comprueba que un documento procesado
        no vuelva a seleccionarse.
        """

        def procesamiento_simulado(documento):

            self.assertEqual(
                documento.estado,
                Documento.EstadoProcesamiento.PROCESANDO
            )

            documento.procesado = True
            documento.estado = (
                Documento.EstadoProcesamiento.PROCESADO
            )

            documento.save(
                update_fields=["procesado", "estado"]
            )

            return {
                "total_fragmentos": 2
            }

        with patch(
            "documentos_app.management.commands.procesar_cola.preparar_documento",
            side_effect=procesamiento_simulado
        ) as procesador:

            call_command(
                "procesar_cola",
                "--una-vez",
                stdout=StringIO()
            )

            call_command(
                "procesar_cola",
                "--una-vez",
                stdout=StringIO()
            )

            self.assertEqual(
                procesador.call_count,
                1
            )

        self.documento.refresh_from_db()

        self.assertTrue(self.documento.procesado)

        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.PROCESADO
        )

    def test_no_procesar_documento_pendiente(self):
        """
        Un documento pendiente no debe procesarse
        hasta entrar en la cola.
        """

        self.documento.estado = (
            Documento.EstadoProcesamiento.PENDIENTE
        )

        self.documento.save(
            update_fields=["estado"]
        )

        with patch(
            "documentos_app.management.commands.procesar_cola.preparar_documento"
        ) as procesador:

            call_command(
                "procesar_cola",
                "--una-vez",
                stdout=StringIO()
            )

            procesador.assert_not_called()

        self.documento.refresh_from_db()

        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.PENDIENTE
        )

    def test_registra_fecha_de_inicio(self):
        """
        Comprueba que el trabajador guarde
        la fecha y hora al comenzar.
        """

        fecha_anterior = timezone.now()

        with patch(
            "documentos_app.management.commands.procesar_cola.preparar_documento",
            return_value={"total_fragmentos": 2}
        ) as procesador:

            call_command(
                "procesar_cola",
                "--una-vez",
                stdout=StringIO()
            )

            procesador.assert_called_once()

        self.documento.refresh_from_db()

        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.PROCESANDO
        )

        self.assertIsNotNone(
            self.documento.inicio_procesamiento
        )

        self.assertGreaterEqual(
            self.documento.inicio_procesamiento,
            fecha_anterior
        )

        self.assertLessEqual(
            self.documento.inicio_procesamiento,
            timezone.now()
        )
