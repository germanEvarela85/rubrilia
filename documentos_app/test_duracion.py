
from datetime import timedelta

from django.test import SimpleTestCase
from django.utils import timezone

from .models import Documento


class PruebasDuracionProcesamiento(SimpleTestCase):

    def setUp(self):
        self.inicio = timezone.now()

    def test_duracion_en_segundos(self):
        """
        Un procesamiento de 45 segundos
        debe mostrar '45 s'.
        """

        documento = Documento(
            inicio_procesamiento=self.inicio,
            fin_procesamiento=(
                self.inicio + timedelta(seconds=45)
            )
        )

        self.assertEqual(
            documento.duracion_procesamiento,
            "45 s"
        )

    def test_duracion_en_minutos(self):
        """
        Un procesamiento de 2 minutos
        y 18 segundos debe mostrar
        '2 min 18 s'.
        """

        documento = Documento(
            inicio_procesamiento=self.inicio,
            fin_procesamiento=(
                self.inicio
                + timedelta(minutes=2, seconds=18)
            )
        )

        self.assertEqual(
            documento.duracion_procesamiento,
            "2 min 18 s"
        )

    def test_duracion_en_horas(self):
        """
        Verificar un procesamiento
        de más de una hora.
        """

        documento = Documento(
            inicio_procesamiento=self.inicio,
            fin_procesamiento=(
                self.inicio
                + timedelta(
                    hours=1,
                    minutes=5,
                    seconds=2
                )
            )
        )

        self.assertEqual(
            documento.duracion_procesamiento,
            "1 h 5 min 2 s"
        )

    def test_documento_sin_finalizar(self):
        """
        Si todavía no terminó,
        no debe mostrar duración.
        """

        documento = Documento(
            inicio_procesamiento=self.inicio,
            fin_procesamiento=None
        )

        self.assertIsNone(
            documento.duracion_procesamiento
        )

    def test_fechas_incorrectas(self):
        """
        Si la fecha de finalización
        es anterior al inicio,
        no debe calcular duración.
        """

        documento = Documento(
            inicio_procesamiento=self.inicio,
            fin_procesamiento=(
                self.inicio - timedelta(minutes=5)
            )
        )

        self.assertIsNone(
            documento.duracion_procesamiento
        )
