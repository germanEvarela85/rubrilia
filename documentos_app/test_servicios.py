
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from .models import Documento, FragmentoDocumento
from .servicios import preparar_documento


class PruebasServicioProcesamiento(TestCase):

    def setUp(self):

        self.documento = Documento.objects.create(
            nombre="DOCUMENTO DE PRUEBA",
            archivo="documentos/prueba_temporal.pdf",
            procesado=False,
            estado=Documento.EstadoProcesamiento.PROCESANDO,
            inicio_procesamiento=timezone.now()
        )

    def test_finalizacion_exitosa(self):
        """
        Verificar que un procesamiento exitoso
        registre la fecha de finalización.
        """

        paginas_simuladas = [
            {
                "pagina": 1,
                "texto": "Texto de prueba."
            }
        ]

        fragmentos_simulados = [
            {
                "pagina": 1,
                "texto": "Texto de prueba."
            }
        ]

        fragmentos_con_embeddings = [
            {
                "pagina": 1,
                "texto": "Texto de prueba.",
                "embedding": [0.1, 0.2, 0.3]
            }
        ]

        with patch(
            "documentos_app.servicios.leer_pdf",
            return_value=paginas_simuladas
        ), patch(
            "documentos_app.servicios.dividir_en_fragmentos",
            return_value=fragmentos_simulados
        ), patch(
            "documentos_app.servicios.preparar_fragmentos",
            return_value=fragmentos_con_embeddings
        ):

            resultado = preparar_documento(
                self.documento
            )

        self.documento.refresh_from_db()

        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.PROCESADO
        )

        self.assertTrue(
            self.documento.procesado
        )

        self.assertIsNotNone(
            self.documento.fin_procesamiento
        )

        self.assertGreaterEqual(
            self.documento.fin_procesamiento,
            self.documento.inicio_procesamiento
        )

        self.assertEqual(
            resultado["total_fragmentos"],
            1
        )

        self.assertEqual(
            FragmentoDocumento.objects.filter(
                documento=self.documento
            ).count(),
            1
        )

    def test_finalizacion_con_error(self):
        """
        Verificar que un error de procesamiento
        también registre la fecha de finalización.
        """

        with patch(
            "documentos_app.servicios.leer_pdf",
            side_effect=ValueError(
                "Error simulado al leer PDF"
            )
        ):

            with self.assertRaises(ValueError):

                preparar_documento(
                    self.documento
                )

        self.documento.refresh_from_db()

        self.assertEqual(
            self.documento.estado,
            Documento.EstadoProcesamiento.ERROR
        )

        self.assertFalse(
            self.documento.procesado
        )

        self.assertIsNotNone(
            self.documento.fin_procesamiento
        )

        self.assertGreaterEqual(
            self.documento.fin_procesamiento,
            self.documento.inicio_procesamiento
        )

        self.assertEqual(
            FragmentoDocumento.objects.filter(
                documento=self.documento
            ).count(),
            0
        )
