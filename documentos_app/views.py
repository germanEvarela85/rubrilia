
from pathlib import Path
from urllib.error import URLError
import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .forms import (
    DocumentoForm,
    RegistroUsuarioForm,
    CompartirDocumentoForm,
)

from .models import Documento, ConsultaDocumento
from .servicios import preparar_documento
from .servicios_ia import responder_pregunta

logger = logging.getLogger(__name__)


@login_required
def inicio(request):

    documentos = Documento.objects.filter(
        Q(propietario=request.user) |
        Q(compartido_con=request.user)
    ).distinct()

    return render(
        request,
        "documentos_app/inicio.html",
        {
            "documentos": documentos,
        }
    )


def registro_usuario(request):

    if request.user.is_authenticated:
        return redirect("documentos_app:inicio")

    if request.method == "POST":

        formulario = RegistroUsuarioForm(request.POST)

        if formulario.is_valid():

            usuario = formulario.save()

            login(request, usuario)

            return redirect("documentos_app:inicio")

    else:
        formulario = RegistroUsuarioForm()

    return render(
        request,
        "documentos_app/registro.html",
        {
            "formulario": formulario,
        }
    )


@login_required
def subir_documento(request):

    if request.method == "POST":

        formulario = DocumentoForm(
            request.POST,
            request.FILES
        )

        if formulario.is_valid():

            documento = formulario.save(commit=False)
            documento.propietario = request.user
            documento.save()

            return redirect("documentos_app:inicio")

    else:
        formulario = DocumentoForm()

    return render(
        request,
        "documentos_app/subir_documento.html",
        {
            "formulario": formulario,
        }
    )




@login_required
@require_POST
def procesar_documento(request, documento_id):
    """
    Coloca un documento en la cola de procesamiento.

    El procesamiento real lo realizará el trabajador
    independiente, no esta petición de Django.
    """

    # Solamente el propietario puede solicitarlo.
    documento = get_object_or_404(
        Documento,
        id=documento_id,
        propietario=request.user
    )

    # No volver a procesar documentos terminados.
    if documento.procesado:

        messages.info(
            request,
            "Este documento ya está procesado."
        )

        return redirect("documentos_app:inicio")

    # Evitar solicitudes duplicadas.
    if documento.estado in [
        Documento.EstadoProcesamiento.EN_COLA,
        Documento.EstadoProcesamiento.PROCESANDO
    ]:

        messages.warning(
            request,
            "Este documento ya está en la cola "
            "o se está procesando."
        )

        return redirect("documentos_app:inicio")

    # Cambiar el estado solamente si el documento
    # sigue pendiente o tiene un error anterior.
    # Esta actualización es atómica en SQLite.
    actualizado = Documento.objects.filter(
        id=documento.id,
        propietario=request.user,
        procesado=False,
        estado__in=[
            Documento.EstadoProcesamiento.PENDIENTE,
            Documento.EstadoProcesamiento.ERROR
        ]
    ).update(
        estado=Documento.EstadoProcesamiento.EN_COLA
    )

    if actualizado:

        messages.success(
            request,
            f"El documento '{documento.nombre}' "
            "fue agregado a la cola de procesamiento."
        )

    else:

        messages.warning(
            request,
            "No se pudo agregar el documento a la cola. "
            "Actualizá la biblioteca e intentá nuevamente."
        )

    return redirect("documentos_app:inicio")



@login_required
def chat_documento(request, documento_id):

    documentos_autorizados = Documento.objects.filter(
        Q(propietario=request.user) |
        Q(compartido_con=request.user)
    ).distinct()

    documento = get_object_or_404(
        documentos_autorizados,
        id=documento_id
    )

    pregunta = ""
    error_chat = None

    if request.method == "POST":

        pregunta = request.POST.get(
            "pregunta", ""
        ).strip()

        if not pregunta:

            error_chat = "Escribí una pregunta."

        else:

            try:
                resultado = responder_pregunta(
                    documento,
                    pregunta
                )

                ConsultaDocumento.objects.create(
                    documento=documento,
                    usuario=request.user,
                    pregunta=pregunta,
                    respuesta=resultado["respuesta"],
                    fuentes=resultado["fuentes"]
                )

                return redirect(
                    "documentos_app:chat_documento",
                    documento_id=documento.id
                )

            except ValueError as error:

                error_chat = str(error)

            except (URLError, TimeoutError, KeyError):

                error_chat = (
                    "No se pudo obtener una respuesta "
                    "de la inteligencia artificial. "
                    "Intentá nuevamente."
                )

    historial = ConsultaDocumento.objects.filter(
        documento=documento,
        usuario=request.user
    )

    return render(
        request,
        "documentos_app/chat.html",
        {
            "documento": documento,
            "pregunta": pregunta,
            "error_chat": error_chat,
            "historial": historial,
        }
    )


@login_required
def ver_documento(request, documento_id):

    documentos_autorizados = Documento.objects.filter(
        Q(propietario=request.user) |
        Q(compartido_con=request.user)
    ).distinct()

    documento = get_object_or_404(
        documentos_autorizados,
        id=documento_id
    )

    try:
        archivo = documento.archivo.open("rb")

    except (OSError, ValueError):
        raise Http404(
            "El archivo PDF no está disponible."
        )

    nombre_archivo = Path(
        documento.archivo.name
    ).name

    return FileResponse(
        archivo,
        content_type="application/pdf",
        as_attachment=False,
        filename=nombre_archivo
    )


@login_required
def compartir_documento(request, documento_id):

    documento = get_object_or_404(
        Documento,
        id=documento_id,
        propietario=request.user
    )

    if request.method == "POST":

        formulario = CompartirDocumentoForm(
            request.POST,
            usuario_actual=request.user
        )

        if formulario.is_valid():

            usuario_destino = formulario.cleaned_data[
                "nombre_usuario"
            ]

            ya_compartido = documento.compartido_con.filter(
                pk=usuario_destino.pk
            ).exists()

            if ya_compartido:

                messages.info(
                    request,
                    f"El documento ya está compartido "
                    f"con {usuario_destino.username}."
                )

            else:

                documento.compartido_con.add(
                    usuario_destino
                )

                messages.success(
                    request,
                    f"Compartiste '{documento.nombre}' "
                    f"con {usuario_destino.username}."
                )

            return redirect(
                "documentos_app:compartir_documento",
                documento_id=documento.id
            )

    else:

        formulario = CompartirDocumentoForm(
            usuario_actual=request.user
        )

    usuarios_compartidos = documento.compartido_con.all()

    return render(
        request,
        "documentos_app/compartir_documento.html",
        {
            "documento": documento,
            "formulario": formulario,
            "usuarios_compartidos": usuarios_compartidos,
        }
    )


@login_required
@require_POST
def quitar_acceso_documento(request, documento_id, usuario_id):

    documento = get_object_or_404(
        Documento,
        id=documento_id,
        propietario=request.user
    )

    usuario = get_object_or_404(
        documento.compartido_con.all(),
        pk=usuario_id
    )

    documento.compartido_con.remove(usuario)

    messages.success(
        request,
        f"Quitaste el acceso de {usuario.username} "
        f"al documento '{documento.nombre}'."
    )

    return redirect(
        "documentos_app:compartir_documento",
        documento_id=documento.id
    )


@login_required
@require_POST
def quitar_de_mi_biblioteca(request, documento_id):
    """
    Permite que un usuario deje de recibir
    un documento compartido por otra persona.
    """

    # Solamente documentos compartidos con el usuario.
    documento = get_object_or_404(
        Documento,
        id=documento_id,
        compartido_con=request.user
    )

    # Quitar únicamente la autorización del usuario actual.
    documento.compartido_con.remove(request.user)

    messages.success(
        request,
        f"Quitaste '{documento.nombre}' "
        f"de tu biblioteca."
    )

    return redirect("documentos_app:inicio")


@login_required
@require_POST
def eliminar_documento(request, documento_id):

    documento = get_object_or_404(
        Documento,
        id=documento_id,
        propietario=request.user
    )

    nombre = documento.nombre
    archivo = documento.archivo

    documento.delete()

    if archivo.name:
        archivo.delete(save=False)

    messages.success(
        request,
        f"El documento '{nombre}' fue eliminado."
    )

    return redirect("documentos_app:inicio")
