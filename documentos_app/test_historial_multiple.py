
from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import (
    Documento,
    ConsultaMultipleDocumento
)


Usuario = get_user_model()


class PruebasHistorialMultiple(TestCase):

    def setUp(self):

        # Crear dos usuarios de prueba.

        self.usuario_1 = Usuario.objects.create_user(
            username="usuario_historial_1",
            password="clave_segura_123"
        )

        self.usuario_2 = Usuario.objects.create_user(
            username="usuario_historial_2",
            password="clave_segura_456"
        )

        # Crear dos documentos ficticios.

        self.documento_1 = Documento.objects.create(
            propietario=self.usuario_1,
            nombre="Manual de empleados",
            archivo="documentos/manual_prueba.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        self.documento_2 = Documento.objects.create(
            propietario=self.usuario_1,
            nombre="Reglamento interno",
            archivo="documentos/reglamento_prueba.pdf",
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )

        # Crear una consulta multidocumento.

        self.consulta = ConsultaMultipleDocumento.objects.create(
            usuario=self.usuario_1,
            documentos_ids_originales=[
                self.documento_1.id,
                self.documento_2.id
            ],
            pregunta="¿Qué obligaciones tienen los empleados?",
            respuesta="Deben respetar horarios y normas internas.",
            fuentes=[
                {
                    "documento_id": self.documento_1.id,
                    "documento": "Manual de empleados",
                    "pagina": 2,
                    "texto": "Los empleados deben cumplir horarios."
                },
                {
                    "documento_id": self.documento_2.id,
                    "documento": "Reglamento interno",
                    "pagina": 7,
                    "texto": "Deben respetar las normas internas."
                }
            ]
        )

        # Asociar los dos PDF a la consulta.

        self.consulta.documentos.set([
            self.documento_1,
            self.documento_2
        ])

    def test_guardar_varios_documentos(self):
        """
        Una consulta debe poder relacionarse
        con varios documentos.
        """

        self.assertEqual(
            self.consulta.documentos.count(),
            2
        )

        ids_guardados = set(
            self.consulta.documentos.values_list(
                "id",
                flat=True
            )
        )

        self.assertEqual(
            ids_guardados,
            {
                self.documento_1.id,
                self.documento_2.id
            }
        )

    def test_conservar_pregunta_respuesta_y_fuentes(self):
        """
        Comprobar que se conserva la información
        necesaria para mostrar el historial.
        """

        self.consulta.refresh_from_db()

        self.assertEqual(
            self.consulta.pregunta,
            "¿Qué obligaciones tienen los empleados?"
        )

        self.assertEqual(
            self.consulta.respuesta,
            "Deben respetar horarios y normas internas."
        )

        self.assertEqual(
            len(self.consulta.fuentes),
            2
        )

        self.assertEqual(
            self.consulta.fuentes[0]["pagina"],
            2
        )

        self.assertEqual(
            self.consulta.fuentes[1]["pagina"],
            7
        )

        self.assertIsNotNone(
            self.consulta.fecha
        )

    def test_historial_separado_por_usuario(self):
        """
        Filtrar el historial por usuario debe
        devolver solamente sus propias consultas.
        """

        ConsultaMultipleDocumento.objects.create(
            usuario=self.usuario_2,
            documentos_ids_originales=[],
            pregunta="Pregunta de otro usuario",
            respuesta="Respuesta privada",
            fuentes=[]
        )

        historial_usuario_1 = (
            ConsultaMultipleDocumento.objects.filter(
                usuario=self.usuario_1
            )
        )

        historial_usuario_2 = (
            ConsultaMultipleDocumento.objects.filter(
                usuario=self.usuario_2
            )
        )

        self.assertEqual(
            historial_usuario_1.count(),
            1
        )

        self.assertEqual(
            historial_usuario_2.count(),
            1
        )

        self.assertEqual(
            historial_usuario_1.first().pregunta,
            "¿Qué obligaciones tienen los empleados?"
        )

        self.assertEqual(
            historial_usuario_2.first().pregunta,
            "Pregunta de otro usuario"
        )

    def test_conservar_ids_si_se_elimina_documento(self):
        """
        Los identificadores originales quedan
        registrados aunque se elimine un PDF.
        """

        id_eliminado = self.documento_2.id

        self.documento_2.delete()

        self.consulta.refresh_from_db()

        self.assertIn(
            id_eliminado,
            self.consulta.documentos_ids_originales
        )

        self.assertEqual(
            self.consulta.documentos.count(),
            1
        )
