
from django.urls import path

from . import views
from . import views_multiples


app_name = "documentos_app"


urlpatterns = [

    path(
        "",
        views.inicio,
        name="inicio"
    ),

    path(
        "registro/",
        views.registro_usuario,
        name="registro"
    ),

    path(
        "subir/",
        views.subir_documento,
        name="subir_documento"
    ),

    # NUEVA RUTA: CONSULTAR VARIOS PDF

    path(
        "consultar-varios/",
        views_multiples.consultar_varios_documentos,
        name="consultar_varios_documentos"
    ),

    # PROCESAMIENTO INDIVIDUAL

    path(
        "documento/<int:documento_id>/procesar/",
        views.procesar_documento,
        name="procesar_documento"
    ),

    # CHAT INDIVIDUAL

    path(
        "documento/<int:documento_id>/chat/",
        views.chat_documento,
        name="chat_documento"
    ),

    # ELIMINAR DOCUMENTO

    path(
        "documento/<int:documento_id>/eliminar/",
        views.eliminar_documento,
        name="eliminar_documento"
    ),

    # VER PDF ORIGINAL

    path(
        "documento/<int:documento_id>/ver/",
        views.ver_documento,
        name="ver_documento"
    ),

    # COMPARTIR DOCUMENTO

    path(
        "documento/<int:documento_id>/compartir/",
        views.compartir_documento,
        name="compartir_documento"
    ),

    # QUITAR ACCESO A UN USUARIO

    path(
        "documento/<int:documento_id>/quitar-acceso/<int:usuario_id>/",
        views.quitar_acceso_documento,
        name="quitar_acceso_documento"
    ),

    # QUITAR DOCUMENTO COMPARTIDO DE MI BIBLIOTECA

    path(
        "documento/<int:documento_id>/quitar-de-mi-biblioteca/",
        views.quitar_de_mi_biblioteca,
        name="quitar_de_mi_biblioteca"
    ),

]
