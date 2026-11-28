
import logging
import time

from django.core.management.base import BaseCommand
from django.utils import timezone

from documentos_app.models import Documento
from documentos_app.servicios import preparar_documento


logger = logging.getLogger(__name__)


class Command(BaseCommand):

    help = "Procesa documentos PDF que están en cola."

    def add_arguments(self, parser):

        parser.add_argument(
            "--una-vez",
            action="store_true",
            help="Revisa la cola una sola vez y termina."
        )

    def procesar_siguiente(self):

        # 1. Buscar el documento más antiguo en cola.
        documento_id = (
            Documento.objects.filter(
                estado=Documento.EstadoProcesamiento.EN_COLA,
                procesado=False
            )
            .order_by("fecha_subida")
            .values_list("id", flat=True)
            .first()
        )

        if documento_id is None:
            return False

        # 2. Reservar el documento y registrar
        # la fecha y hora de inicio.
        #
        # La actualización condicional evita que
        # dos trabajadores reserven el mismo
        # documento al mismo tiempo.
        reservado = Documento.objects.filter(
            id=documento_id,
            estado=Documento.EstadoProcesamiento.EN_COLA,
            procesado=False
        ).update(
            estado=Documento.EstadoProcesamiento.PROCESANDO,
            inicio_procesamiento=timezone.now()
        )

        if reservado == 0:
            return False

        try:

            documento = Documento.objects.get(
                id=documento_id
            )

            self.stdout.write(
                f"Procesando: {documento.nombre}"
            )

            self.stdout.write(
                f"Inicio: {timezone.localtime(documento.inicio_procesamiento):%d/%m/%Y %H:%M:%S}"
            )

            # 3. Procesar el PDF con Ollama.
            resultado = preparar_documento(documento)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Completado: {documento.nombre} | "
                    f"{resultado['total_fragmentos']} fragmentos"
                )
            )

        except Documento.DoesNotExist:

            self.stdout.write(
                "El documento fue eliminado antes "
                "de comenzar su procesamiento."
            )

        except Exception:

            logger.exception(
                "Falló el procesamiento del documento %s",
                documento_id
            )

            self.stderr.write(
                f"Error al procesar documento {documento_id}."
            )

        return True

    def handle(self, *args, **options):

        self.stdout.write(
            "DOCUMIND AI - Trabajador de documentos iniciado."
        )

        try:

            while True:

                encontro_trabajo = self.procesar_siguiente()

                if options["una_vez"]:
                    break

                if not encontro_trabajo:
                    time.sleep(3)

        except KeyboardInterrupt:

            self.stdout.write(
                "\nTrabajador detenido."
            )
