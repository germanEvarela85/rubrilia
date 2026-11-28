
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from documentos_app.models import Documento


class Command(BaseCommand):

    help = (
        "Recupera documentos que quedaron en estado "
        "'procesando' después de interrumpir el trabajador."
    )

    def add_arguments(self, parser):

        parser.add_argument(
            "--confirmar",
            action="store_true",
            help="Confirma la recuperación de documentos."
        )

        parser.add_argument(
            "--minutos",
            type=int,
            default=None,
            help=(
                "Selecciona documentos que comenzaron a procesarse "
                "hace al menos esta cantidad de minutos."
            )
        )

    def handle(self, *args, **options):

        minutos = options["minutos"]

        if minutos is not None and minutos < 1:
            raise CommandError(
                "El valor de --minutos debe ser mayor que cero."
            )

        documentos = Documento.objects.filter(
            estado=Documento.EstadoProcesamiento.PROCESANDO,
            procesado=False
        )

        # Filtrar por antigüedad cuando se solicita.
        if minutos is not None:

            limite = timezone.now() - timedelta(
                minutes=minutos
            )

            documentos = documentos.filter(
                inicio_procesamiento__lte=limite
            )

        cantidad = documentos.count()

        if cantidad == 0:

            self.stdout.write(
                self.style.SUCCESS(
                    "No hay documentos que cumplan "
                    "los criterios de recuperación."
                )
            )

            return

        self.stdout.write(
            f"Documentos encontrados: {cantidad}"
        )

        for documento in documentos:

            if documento.inicio_procesamiento:

                fecha_inicio = timezone.localtime(
                    documento.inicio_procesamiento
                ).strftime("%d/%m/%Y %H:%M:%S")

            else:

                fecha_inicio = "Sin fecha registrada"

            self.stdout.write(
                f"- ID {documento.id}: {documento.nombre} "
                f"| Inicio: {fecha_inicio}"
            )

        if not options["confirmar"]:

            self.stdout.write(
                "\nNo se modificó ningún documento."
            )

            self.stdout.write(
                "Para recuperarlos, primero asegurate "
                "de que el trabajador esté detenido."
            )

            self.stdout.write(
                "Después ejecutá el comando "
                "con la opción --confirmar."
            )

            return

        # Esta acción solo debe realizarse cuando
        # el trabajador anterior está detenido.
        recuperados = documentos.update(
            estado=Documento.EstadoProcesamiento.EN_COLA,
            inicio_procesamiento=None
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Documentos recuperados: {recuperados}"
            )
        )

        self.stdout.write(
            "Los documentos volvieron a la cola "
            "y podrán procesarse nuevamente."
        )
