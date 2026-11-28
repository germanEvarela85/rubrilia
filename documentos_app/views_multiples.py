
from urllib.error import URLError

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render

from .models import (
    Documento,
    ConsultaMultipleDocumento
)

from .servicios_ia import responder_pregunta_multiple


@login_required
def consultar_varios_documentos(request):
    """
    Permite consultar varios PDF procesados.

    Guarda las consultas exitosas y prepara
    un historial privado para cada usuario.
    """

    # 1. Documentos a los que tiene acceso
    # el usuario conectado.

    documentos_autorizados = (
        Documento.objects.filter(
            Q(propietario=request.user) |
            Q(compartido_con=request.user)
        )
        .distinct()
    )

    # 2. Para nuevas consultas, mostrar
    # solamente documentos procesados.

    documentos_disponibles = (
        documentos_autorizados.filter(
            procesado=True,
            estado=Documento.EstadoProcesamiento.PROCESADO
        )
        .order_by("nombre")
    )

    pregunta = ""
    respuesta = None
    fuentes = []
    error = None
    seleccionados = []

    # 3. Procesar una nueva pregunta.

    if request.method == "POST":

        pregunta = request.POST.get(
            "pregunta", ""
        ).strip()

        ids_recibidos = request.POST.getlist(
            "documentos"
        )

        try:

            ids_documentos = [
                int(valor)
                for valor in ids_recibidos
            ]

            seleccionados = ids_documentos

        except (ValueError, TypeError):

            ids_documentos = []

            error = (
                "La selección de documentos "
                "no es válida."
            )

        # 4. Validaciones.

        if error is None:

            if len(ids_documentos) != len(
                set(ids_documentos)
            ):

                error = (
                    "No podés seleccionar "
                    "el mismo documento dos veces."
                )

            elif not 2 <= len(ids_documentos) <= 3:

                error = (
                    "Seleccioná entre dos "
                    "y tres documentos."
                )

            elif not pregunta:

                error = "Escribí una pregunta."

        # 5. Comprobar los permisos
        # de todos los PDF seleccionados.

        if error is None:

            documentos = list(
                documentos_disponibles.filter(
                    id__in=ids_documentos
                )
            )

            if len(documentos) != len(
                ids_documentos
            ):

                error = (
                    "Uno o más documentos no están "
                    "disponibles para tu usuario."
                )

            else:

                # 6. Consultar la inteligencia artificial.

                try:

                    resultado = responder_pregunta_multiple(
                        documentos,
                        pregunta
                    )

                    # 7. Verificar nuevamente los permisos.
                    # Un propietario podría haber quitado
                    # el acceso mientras Ollama respondía.

                    documentos_actualizados = list(
                        documentos_disponibles.filter(
                            id__in=ids_documentos
                        )
                    )

                    if len(documentos_actualizados) != len(
                        ids_documentos
                    ):

                        error = (
                            "El acceso a uno de los documentos "
                            "cambió durante la consulta. "
                            "Volvé a intentarlo."
                        )

                    else:

                        respuesta = resultado["respuesta"]
                        fuentes = resultado["fuentes"]

                        # 8. Guardar el historial solamente
                        # cuando la consulta fue exitosa.

                        with transaction.atomic():

                            consulta = (
                                ConsultaMultipleDocumento.objects.create(
                                    usuario=request.user,
                                    documentos_ids_originales=ids_documentos,
                                    pregunta=pregunta,
                                    respuesta=respuesta,
                                    fuentes=fuentes
                                )
                            )

                            consulta.documentos.set(
                                documentos_actualizados
                            )

                except ValueError as excepcion:

                    error = str(excepcion)

                except (
                    URLError,
                    TimeoutError,
                    KeyError
                ):

                    error = (
                        "No se pudo obtener una respuesta "
                        "de la inteligencia artificial. "
                        "Intentá nuevamente."
                    )

    # 9. Obtener los identificadores de TODOS
    # los documentos accesibles actualmente.

    ids_autorizados = set(
        documentos_autorizados.values_list(
            "id",
            flat=True
        )
    )

    # 10. Buscar las conversaciones del usuario.
    # Nunca se recuperan conversaciones ajenas.

    consultas_guardadas = (
        ConsultaMultipleDocumento.objects.filter(
            usuario=request.user
        )
        .prefetch_related("documentos")
        .order_by("-fecha")
    )

    historial = []

    for consulta in consultas_guardadas:

        ids_originales = (
            consulta.documentos_ids_originales
        )

        if not isinstance(
            ids_originales, list
        ):
            continue

        if len(ids_originales) < 2:
            continue

        # Verificar que cada documento original
        # todavía exista y esté autorizado.

        if not all(
            isinstance(documento_id, int)
            and documento_id in ids_autorizados
            for documento_id in ids_originales
        ):
            continue

        # La consulta puede mostrarse.
        historial.append(consulta)

    # 11. Mostrar la pantalla.

    return render(
        request,
        "documentos_app/chat_multiple.html",
        {
            "documentos": documentos_disponibles,
            "pregunta": pregunta,
            "respuesta": respuesta,
            "fuentes": fuentes,
            "error": error,
            "seleccionados": seleccionados,
            "historial": historial,
        }
    )
