
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Documento, ConsultaMultipleDocumento


Usuario = get_user_model()


class PruebasHistorialVistasMultiples(TestCase):

    def setUp(self):

        # Crear dos usuarios ficticios.
        self.usuario_1 = Usuario.objects.create_user(
            username="historial_usuario_1",
            password="clave_segura_123"
        )

        self.usuario_2 = Usuario.objects.create_user(
            username="historial_usuario_2",
            password="clave_segura_456"
        )

        # Primer documento: pertenece al usuario 1.
        self.documento_1 = Documento.objects.create(
            propietario=self.usuario_1,
            nombre="Manual de empleados",
            archivo="documentos/manual_historial.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        # Segundo documento: pertenece al usuario 2.
        self.documento_2 = Documento.objects.create(
            propietario=self.usuario_2,
            nombre="Reglamento interno",
            archivo="documentos/reglamento_historial.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        # Compartir el segundo PDF con el usuario 1.
        self.documento_2.compartido_con.add(
            self.usuario_1
        )

        self.url = reverse(
            "documentos_app:consultar_varios_documentos"
        )

        # Respuesta simulada de Ollama.
        self.resultado_simulado = {
            "respuesta": (
                "Los empleados deben respetar "
                "los horarios y las normas internas."
            ),
            "fuentes": [
                {
                    "documento_id": self.documento_1.id,
                    "documento": "Manual de empleados",
                    "pagina": 2,
                    "texto": "Cumplimiento de horarios."
                },
                {
                    "documento_id": self.documento_2.id,
                    "documento": "Reglamento interno",
                    "pagina": 7,
                    "texto": "Normas internas."
                }
            ]
        }

    def crear_consulta_simulada(self):
        """
        Simula una pregunta exitosa sobre dos PDF.
        No ejecuta Ollama.
        """

        self.client.force_login(self.usuario_1)

        with patch(
            "documentos_app.views_multiples.responder_pregunta_multiple",
            return_value=self.resultado_simulado
        ) as ia_simulada:

            respuesta = self.client.post(
                self.url,
                {
                    "documentos": [
                        str(self.documento_1.id),
                        str(self.documento_2.id)
                    ],
                    "pregunta": (
                        "¿Qué obligaciones tienen "
                        "los empleados?"
                    )
                }
            )

            ia_simulada.assert_called_once()

        self.assertEqual(
            respuesta.status_code,
            200
        )

        return respuesta

    def test_guardar_y_mostrar_historial(self):
        """
        La consulta debe guardarse en SQLite
        y aparecer en el historial del usuario.
        """

        respuesta = self.crear_consulta_simulada()

        self.assertEqual(
            ConsultaMultipleDocumento.objects.count(),
            1
        )

        consulta = ConsultaMultipleDocumento.objects.get()

        self.assertEqual(
            consulta.usuario,
            self.usuario_1
        )

        self.assertEqual(
            consulta.pregunta,
            "¿Qué obligaciones tienen los empleados?"
        )

        self.assertEqual(
            consulta.respuesta,
            self.resultado_simulado["respuesta"]
        )

        self.assertEqual(
            consulta.fuentes,
            self.resultado_simulado["fuentes"]
        )

        self.assertEqual(
            set(consulta.documentos.values_list("id", flat=True)),
            {
                self.documento_1.id,
                self.documento_2.id
            }
        )

        self.assertEqual(
            set(consulta.documentos_ids_originales),
            {
                self.documento_1.id,
                self.documento_2.id
            }
        )

        self.assertIn(
            consulta,
            respuesta.context["historial"]
        )

    def test_otro_usuario_no_ve_historial(self):
        """
        Una conversación no debe aparecer
        en el historial de otro usuario.
        """

        self.crear_consulta_simulada()

        self.client.force_login(self.usuario_2)

        respuesta = self.client.get(self.url)

        self.assertEqual(
            respuesta.status_code,
            200
        )

        self.assertEqual(
            len(respuesta.context["historial"]),
            0
        )

    def test_ocultar_historial_si_se_revoca_acceso(self):
        """
        Si el propietario revoca el acceso
        a un documento compartido, la conversación
        deja de mostrarse.
        """

        self.crear_consulta_simulada()

        # Simular que el propietario quita el acceso.
        self.documento_2.compartido_con.remove(
            self.usuario_1
        )

        respuesta = self.client.get(self.url)

        self.assertEqual(
            len(respuesta.context["historial"]),
            0
        )

        # La conversación sigue guardada,
        # pero ya no es visible.
        self.assertEqual(
            ConsultaMultipleDocumento.objects.count(),
            1
        )

    def test_ocultar_historial_si_se_elimina_pdf(self):
        """
        Si desaparece uno de los documentos
        originales, no se debe mostrar
        una conversación que lo utilizaba.
        """

        self.crear_consulta_simulada()

        self.documento_2.delete()

        respuesta = self.client.get(self.url)

        self.assertEqual(
            len(respuesta.context["historial"]),
            0
        )

        self.assertEqual(
            ConsultaMultipleDocumento.objects.count(),
            1
        )

    def test_no_guardar_si_falla_ollama(self):
        """
        Si la IA devuelve un error,
        no debe crearse una conversación.
        """

        self.client.force_login(self.usuario_1)

        with patch(
            "documentos_app.views_multiples.responder_pregunta_multiple",
            side_effect=ValueError(
                "Error simulado de inteligencia artificial."
            )
        ):

            respuesta = self.client.post(
                self.url,
                {
                    "documentos": [
                        str(self.documento_1.id),
                        str(self.documento_2.id)
                    ],
                    "pregunta": (
                        "¿Qué dicen los documentos?"
                    )
                }
            )

        self.assertEqual(
            respuesta.status_code,
            200
        )

        self.assertIsNotNone(
            respuesta.context["error"]
        )

        self.assertEqual(
            ConsultaMultipleDocumento.objects.count(),
            0
        )
