
from django.conf import settings
from django.db import models


class Documento(models.Model):

    class EstadoProcesamiento(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_COLA = "en_cola", "En cola"
        PROCESANDO = "procesando", "Procesando"
        PROCESADO = "procesado", "Procesado"
        ERROR = "error", "Error"

    propietario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="documentos",
        null=True,
        blank=True
    )

    compartido_con = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="documentos_compartidos",
        blank=True
    )

    nombre = models.CharField(max_length=200)

    archivo = models.FileField(
        upload_to="documentos/"
    )

    fecha_subida = models.DateTimeField(
        auto_now_add=True
    )

    # Campo original, conservado por compatibilidad.
    procesado = models.BooleanField(
        default=False
    )

    # Estado detallado del procesamiento.
    estado = models.CharField(
        max_length=20,
        choices=EstadoProcesamiento.choices,
        default=EstadoProcesamiento.PENDIENTE
    )

    # Momento en que comienza el procesamiento.
    inicio_procesamiento = models.DateTimeField(
        null=True,
        blank=True
    )

    # Momento en que finaliza el procesamiento.
    fin_procesamiento = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return self.nombre

    @property
    def duracion_procesamiento(self):
        """
        Calcula cuánto tardó el procesamiento del PDF.

        Devuelve una duración legible o None
        cuando todavía no existen ambas fechas.
        """

        if (
            self.inicio_procesamiento is None
            or self.fin_procesamiento is None
        ):
            return None

        diferencia = (
            self.fin_procesamiento
            - self.inicio_procesamiento
        )

        total_segundos = int(
            diferencia.total_seconds()
        )

        if total_segundos < 0:
            return None

        horas, resto = divmod(
            total_segundos,
            3600
        )

        minutos, segundos = divmod(
            resto,
            60
        )

        if horas > 0:
            return (
                f"{horas} h "
                f"{minutos} min "
                f"{segundos} s"
            )

        if minutos > 0:
            return (
                f"{minutos} min "
                f"{segundos} s"
            )

        return f"{segundos} s"

    class Meta:
        ordering = ["-fecha_subida"]
        verbose_name = "Documento"
        verbose_name_plural = "Documentos"


class FragmentoDocumento(models.Model):

    documento = models.ForeignKey(
        Documento,
        on_delete=models.CASCADE,
        related_name="fragmentos"
    )

    pagina = models.PositiveIntegerField()

    texto = models.TextField()

    embedding = models.JSONField()

    def __str__(self):
        return (
            f"{self.documento.nombre} - "
            f"Página {self.pagina}"
        )

    class Meta:
        verbose_name = "Fragmento"
        verbose_name_plural = "Fragmentos"


class ConsultaDocumento(models.Model):

    documento = models.ForeignKey(
        Documento,
        on_delete=models.CASCADE,
        related_name="consultas"
    )

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="consultas_documentos",
        null=True,
        blank=True
    )

    pregunta = models.TextField()

    respuesta = models.TextField()

    fuentes = models.JSONField(
        default=list
    )

    fecha = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"Consulta sobre {self.documento.nombre} "
            f"- {self.fecha:%d/%m/%Y}"
        )

    class Meta:
        ordering = ["fecha"]
        verbose_name = "Consulta"
        verbose_name_plural = "Consultas"


class ConsultaMultipleDocumento(models.Model):
    """
    Guarda las consultas realizadas sobre
    varios PDF simultáneamente.

    El historial pertenece a un usuario
    y mantiene referencias a los documentos.
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="consultas_multiples"
    )

    documentos = models.ManyToManyField(
        Documento,
        related_name="consultas_multidocumento"
    )

    # Guarda los identificadores originales.
    # Permite verificar permisos incluso si
    # posteriormente se elimina un documento.
    documentos_ids_originales = models.JSONField(
        default=list
    )

    pregunta = models.TextField()

    respuesta = models.TextField()

    fuentes = models.JSONField(
        default=list
    )

    fecha = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"Consulta múltiple de {self.usuario.username} "
            f"- {self.fecha:%d/%m/%Y}"
        )

    class Meta:
        ordering = ["fecha"]
        verbose_name = "Consulta multidocumento"
        verbose_name_plural = "Consultas multidocumento"
