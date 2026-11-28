
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Documento


Usuario = get_user_model()


class PruebasSeguridadMultidocumento(TestCase):

    def setUp(self):

        # Crear dos usuarios ficticios.
        self.usuario = Usuario.objects.create_user(
            username="usuario_prueba",
            password="clave_prueba_123"
        )

        self.otro_usuario = Usuario.objects.create_user(
            username="otro_usuario_prueba",
            password="clave_prueba_456"
        )

        # Documento propio y procesado.
        self.propio = Documento.objects.create(
            propietario=self.usuario,
            nombre="Manual propio",
            archivo="documentos/manual_prueba.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        # Documento compartido por otro usuario.
        self.compartido = Documento.objects.create(
            propietario=self.otro_usuario,
            nombre="Reglamento compartido",
            archivo="documentos/reglamento_prueba.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        self.compartido.compartido_con.add(
            self.usuario
        )

        # Documento privado de otro usuario.
        self.privado = Documento.objects.create(
            propietario=self.otro_usuario,
            nombre="Contrato privado",
            archivo="documentos/privado_prueba.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        # Documento propio pendiente.
        self.pendiente = Documento.objects.create(
            propietario=self.usuario,
            nombre="Documento pendiente",
            archivo="documentos/pendiente_prueba.pdf",
            procesado=False,
            estado=Documento.EstadoProcesamiento.PENDIENTE
        )

        self.url = reverse(
            "documentos_app:consultar_varios_documentos"
        )

    def test_requiere_iniciar_sesion(self):
        """
        Una persona sin sesión iniciada
        no puede acceder a la consulta.
        """

        respuesta = self.client.get(self.url)

        self.assertEqual(
            respuesta.status_code,
            302
        )

        self.assertIn(
            "/cuentas/login/",
            respuesta["Location"]
        )

    def test_mostrar_solo_documentos_autorizados(self):
        """
        La pantalla debe mostrar documentos
        propios y compartidos, pero nunca
        privados ni pendientes.
        """

        self.client.force_login(self.usuario)

        respuesta = self.client.get(self.url)

        self.assertEqual(
            respuesta.status_code,
            200
        )

        documentos = list(
            respuesta.context["documentos"]
        )

        ids_visibles = {
            documento.id
            for documento in documentos
        }

        self.assertIn(
            self.propio.id,
            ids_visibles
        )

        self.assertIn(
            self.compartido.id,
            ids_visibles
        )

        self.assertNotIn(
            self.privado.id,
            ids_visibles
        )

        self.assertNotIn(
            self.pendiente.id,
            ids_visibles
        )

    @patch(
        "documentos_app.views_multiples.responder_pregunta_multiple"
    )
    def test_permitir_documentos_compartidos(self, ia_simulada):
        """
        Se permite consultar conjuntamente
        un documento propio y uno compartido.
        """

        self.client.force_login(self.usuario)

        ia_simulada.return_value = {
            "respuesta": "Respuesta simulada.",
            "fuentes": []
        }

        respuesta = self.client.post(
            self.url,
            {
                "documentos": [
                    str(self.propio.id),
                    str(self.compartido.id)
                ],
                "pregunta": "¿Qué dicen estos documentos?"
            }
        )

        self.assertEqual(
            respuesta.status_code,
            200
        )

        ia_simulada.assert_called_once()

        argumentos, _ = ia_simulada.call_args

        ids_consultados = {
            documento.id
            for documento in argumentos[0]
        }

        self.assertEqual(
            ids_consultados,
            {
                self.propio.id,
                self.compartido.id
            }
        )

        self.assertEqual(
            respuesta.context["respuesta"],
            "Respuesta simulada."
        )

    @patch(
        "documentos_app.views_multiples.responder_pregunta_multiple"
    )
    def test_bloquear_documento_privado(self, ia_simulada):
        """
        Modificar manualmente los identificadores
        no debe permitir consultar archivos privados.
        """

        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            self.url,
            {
                "documentos": [
                    str(self.propio.id),
                    str(self.privado.id)
                ],
                "pregunta": "¿Qué contiene el archivo privado?"
            }
        )

        self.assertEqual(
            respuesta.status_code,
            200
        )

        self.assertIsNotNone(
            respuesta.context["error"]
        )

        ia_simulada.assert_not_called()

    @patch(
        "documentos_app.views_multiples.responder_pregunta_multiple"
    )
    def test_bloquear_documento_pendiente(self, ia_simulada):
        """
        No se pueden consultar documentos
        que todavía no fueron procesados.
        """

        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            self.url,
            {
                "documentos": [
                    str(self.propio.id),
                    str(self.pendiente.id)
                ],
                "pregunta": "¿Qué información contienen?"
            }
        )

        self.assertIsNotNone(
            respuesta.context["error"]
        )

        ia_simulada.assert_not_called()

    @patch(
        "documentos_app.views_multiples.responder_pregunta_multiple"
    )
    def test_rechazar_documentos_duplicados(self, ia_simulada):
        """
        Un usuario no puede seleccionar
        dos veces el mismo documento.
        """

        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            self.url,
            {
                "documentos": [
                    str(self.propio.id),
                    str(self.propio.id)
                ],
                "pregunta": "¿Qué dice el documento?"
            }
        )

        self.assertIsNotNone(
            respuesta.context["error"]
        )

        ia_simulada.assert_not_called()

    @patch(
        "documentos_app.views_multiples.responder_pregunta_multiple"
    )
    def test_rechazar_identificadores_invalidos(self, ia_simulada):
        """
        Los identificadores de documentos
        deben ser números válidos.
        """

        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            self.url,
            {
                "documentos": [
                    str(self.propio.id),
                    "documento_invalido"
                ],
                "pregunta": "¿Qué información contienen?"
            }
        )

        self.assertIsNotNone(
            respuesta.context["error"]
        )

        ia_simulada.assert_not_called()
