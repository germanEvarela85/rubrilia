
from unittest.mock import patch

from django.test import TestCase

from .models import Documento, FragmentoDocumento
from .servicios_ia import responder_pregunta_multiple


class PruebasIAMultiple(TestCase):

    def setUp(self):
        """
        Crear dos documentos ficticios
        con sus fragmentos y embeddings.
        """

        self.documento_1 = Documento.objects.create(
            nombre="Manual de empleados",
            archivo="documentos/manual.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        self.documento_2 = Documento.objects.create(
            nombre="Reglamento interno",
            archivo="documentos/reglamento.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        FragmentoDocumento.objects.create(
            documento=self.documento_1,
            pagina=2,
            texto="Los empleados deben cumplir sus horarios.",
            embedding=[0.1, 0.2, 0.3]
        )

        FragmentoDocumento.objects.create(
            documento=self.documento_1,
            pagina=4,
            texto="Los empleados tienen derecho a vacaciones.",
            embedding=[0.2, 0.3, 0.4]
        )

        FragmentoDocumento.objects.create(
            documento=self.documento_2,
            pagina=7,
            texto="El reglamento establece normas de convivencia.",
            embedding=[0.3, 0.4, 0.5]
        )

    def test_consultar_dos_documentos(self):
        """
        Verificar que se realiza una sola
        búsqueda y una sola consulta a Ollama.
        """

        resultados_simulados = [
            {
                "pagina": 1,
                "texto": "Los empleados tienen derecho a vacaciones.",
                "similitud": 0.95
            },
            {
                "pagina": 2,
                "texto": "El reglamento establece normas de convivencia.",
                "similitud": 0.90
            },
            {
                "pagina": 0,
                "texto": "Los empleados deben cumplir sus horarios.",
                "similitud": 0.80
            }
        ]

        with patch(
            "documentos_app.servicios_ia.buscar_semanticamente",
            return_value=resultados_simulados
        ) as buscador:

            with patch(
                "documentos_app.servicios_ia.consultar_ia",
                return_value="Respuesta de prueba."
            ) as inteligencia_artificial:

                resultado = responder_pregunta_multiple(
                    [
                        self.documento_1,
                        self.documento_2
                    ],
                    "¿Qué obligaciones y derechos existen?"
                )

        buscador.assert_called_once()
        inteligencia_artificial.assert_called_once()

        self.assertEqual(
            resultado["respuesta"],
            "Respuesta de prueba."
        )

        self.assertEqual(
            len(resultado["fuentes"]),
            2
        )

    def test_conservar_documento_y_pagina(self):
        """
        Verificar que las fuentes conservan
        el nombre del PDF y la página real.
        """

        resultados_simulados = [
            {
                "pagina": 2,
                "texto": "El reglamento establece normas de convivencia.",
                "similitud": 0.93
            },
            {
                "pagina": 1,
                "texto": "Los empleados tienen derecho a vacaciones.",
                "similitud": 0.89
            }
        ]

        with patch(
            "documentos_app.servicios_ia.buscar_semanticamente",
            return_value=resultados_simulados
        ):

            with patch(
                "documentos_app.servicios_ia.consultar_ia",
                return_value="Respuesta simulada."
            ):

                resultado = responder_pregunta_multiple(
                    [
                        self.documento_1,
                        self.documento_2
                    ],
                    "¿Qué dicen los documentos?"
                )

        fuentes = resultado["fuentes"]

        self.assertEqual(
            fuentes[0]["documento"],
            "Reglamento interno"
        )

        self.assertEqual(
            fuentes[0]["pagina"],
            7
        )

        self.assertEqual(
            fuentes[1]["documento"],
            "Manual de empleados"
        )

        self.assertEqual(
            fuentes[1]["pagina"],
            4
        )

        self.assertEqual(
            fuentes[0]["documento_id"],
            self.documento_2.id
        )

        self.assertEqual(
            fuentes[1]["documento_id"],
            self.documento_1.id
        )

    def test_rechazar_documento_sin_procesar(self):
        """
        No se debe consultar un documento
        que todavía no fue procesado.
        """

        self.documento_2.procesado = False

        self.documento_2.save(
            update_fields=["procesado"]
        )

        with patch(
            "documentos_app.servicios_ia.consultar_ia"
        ) as inteligencia_artificial:

            with self.assertRaises(ValueError):

                responder_pregunta_multiple(
                    [
                        self.documento_1,
                        self.documento_2
                    ],
                    "¿Qué dicen los documentos?"
                )

            inteligencia_artificial.assert_not_called()

    def test_limite_de_tres_documentos(self):
        """
        Rechazar una consulta que supere
        el máximo de tres documentos.
        """

        documento_3 = Documento.objects.create(
            nombre="Contrato",
            archivo="documentos/contrato.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        documento_4 = Documento.objects.create(
            nombre="Procedimientos",
            archivo="documentos/procedimientos.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        with self.assertRaises(ValueError):

            responder_pregunta_multiple(
                [
                    self.documento_1,
                    self.documento_2,
                    documento_3,
                    documento_4
                ],
                "¿Qué información contienen?"
            )

    def test_documento_sin_fragmentos(self):
        """
        Detectar un documento procesado
        que no tenga fragmentos guardados.
        """

        documento_vacio = Documento.objects.create(
            nombre="Documento vacío",
            archivo="documentos/vacio.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        with patch(
            "documentos_app.servicios_ia.consultar_ia"
        ) as inteligencia_artificial:

            with self.assertRaises(ValueError):

                responder_pregunta_multiple(
                    [documento_vacio],
                    "¿Qué contiene este documento?"
                )

            inteligencia_artificial.assert_not_called()
