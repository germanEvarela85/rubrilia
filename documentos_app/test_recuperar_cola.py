
from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from .models import Documento


class PruebasRecuperacionCola(TestCase):

    def setUp(self):
        """
        Crear un documento ficticio que quedó
        en estado procesando.
        """

        self.documento = Documento.objects.create(
            nombre="PDF DE PRUEBA",
            archivo="documentos/prueba_temporal.pdf",
            procesado=False,
            estado=Documento.EstadoProcesamiento.PROCESANDO
        )

    def test_sin_confirmacion(self):
        """
        El comando debe detectar el documento,
        pero no modificar su estado.
        """

        salida = StringIO()

        call_command(
            "recuperar_cola",
            stdout=salida
        )

        self.documento.refresh_from_db()

        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.PROCESANDO
        )

        self.assertIn(
            "Documentos encontrados: 1",
            salida.getvalue()
        )

    def test_con_confirmacion(self):
        """
        El comando debe devolver el documento
        a la cola de procesamiento.
        """

        salida = StringIO()

        call_command(
            "recuperar_cola",
            "--confirmar",
            stdout=salida
        )

        self.documento.refresh_from_db()

        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.EN_COLA
        )

        self.assertFalse(
            self.documento.procesado
        )

    def test_no_modificar_documentos_procesados(self):
        """
        La recuperación no debe modificar
        documentos terminados correctamente.
        """

        terminado = Documento.objects.create(
            nombre="PDF TERMINADO",
            archivo="documentos/terminado.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        salida = StringIO()

        call_command(
            "recuperar_cola",
            "--confirmar",
            stdout=salida
        )

        terminado.refresh_from_db()

        self.assertEqual(
            terminado.estado,
            Documento.EstadoProcesamiento.PROCESADO
        )

        self.assertTrue(
            terminado.procesado
        )

    def test_filtro_por_antiguedad(self):
        """
        Un documento antiguo debe recuperarse.
        Uno reciente debe conservar su estado.
        """

        ahora = timezone.now()

        # Documento iniciado hace dos horas.
        self.documento.inicio_procesamiento = (
            ahora - timedelta(minutes=120)
        )

        self.documento.save(
            update_fields=["inicio_procesamiento"]
        )

        # Documento iniciado hace diez minutos.
        reciente = Documento.objects.create(
            nombre="PDF RECIENTE",
            archivo="documentos/reciente.pdf",
            procesado=False,
            estado=Documento.EstadoProcesamiento.PROCESANDO,
            inicio_procesamiento=(
                ahora - timedelta(minutes=10)
            )
        )

        salida = StringIO()

        call_command(
            "recuperar_cola",
            "--minutos",
            "60",
            "--confirmar",
            stdout=salida
        )

        self.documento.refresh_from_db()
        reciente.refresh_from_db()

        # El documento antiguo vuelve a la cola.
        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.EN_COLA
        )

        self.assertIsNone(
            self.documento.inicio_procesamiento
        )

        # El documento reciente no se modifica.
        self.assertEqual(
            reciente.estado,
            Documento.EstadoProcesamiento.PROCESANDO
        )

        self.assertIsNotNone(
            reciente.inicio_procesamiento
        )

        self.assertIn(
            "Documentos recuperados: 1",
            salida.getvalue()
        )

    def test_documento_sin_fecha_con_filtro(self):
        """
        Los documentos sin fecha registrada
        quedan excluidos del filtro por minutos.
        """

        salida = StringIO()

        call_command(
            "recuperar_cola",
            "--minutos",
            "60",
            "--confirmar",
            stdout=salida
        )

        self.documento.refresh_from_db()

        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.PROCESANDO
        )

        self.assertIsNone(
            self.documento.inicio_procesamiento
        )

    def test_rechazar_minutos_invalidos(self):
        """
        El comando debe rechazar un valor
        de minutos igual a cero.
        """

        with self.assertRaises(CommandError):

            call_command(
                "recuperar_cola",
                "--minutos",
                "0",
                stdout=StringIO()
            )
