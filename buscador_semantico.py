
import json
import math
import re

from urllib import request

from lector_pdf import leer_pdf
from fragmentador import dividir_en_fragmentos


URL_EMBEDDINGS = "http://localhost:11434/api/embed"
MODELO_EMBEDDINGS = "embeddinggemma"

TAMANO_LOTE = 4


def generar_embeddings(textos):
    """Genera embeddings de varios textos con Ollama."""

    if not textos:
        return []

    datos = {
        "model": MODELO_EMBEDDINGS,
        "input": textos
    }

    solicitud = request.Request(
        URL_EMBEDDINGS,
        data=json.dumps(datos).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with request.urlopen(solicitud, timeout=300) as respuesta:
        resultado = json.load(respuesta)

    embeddings = resultado.get("embeddings", [])

    if len(embeddings) != len(textos):
        raise RuntimeError(
            "Ollama devolvió una cantidad incorrecta "
            "de embeddings."
        )

    return embeddings


def generar_embedding(texto):
    """Genera un embedding para una pregunta."""

    return generar_embeddings([texto])[0]


def similitud_coseno(vector_a, vector_b):
    """Calcula la similitud entre dos vectores."""

    producto = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    norma_a = math.sqrt(
        sum(a * a for a in vector_a)
    )

    norma_b = math.sqrt(
        sum(b * b for b in vector_b)
    )

    if norma_a == 0 or norma_b == 0:
        return 0

    return producto / (norma_a * norma_b)


def es_pregunta_sobre_web(pregunta):
    """
    Detecta preguntas relacionadas con
    direcciones web, sitios o dominios.
    """

    pregunta = pregunta.lower()

    expresiones = [
        "sitio web",
        "página web",
        "pagina web",
        "url",
        "dominio",
        "enlace",
        "dirección web",
        "direccion web",
        "sitio de internet"
    ]

    return any(
        expresion in pregunta
        for expresion in expresiones
    )


def contiene_dominio(texto):
    """
    Detecta posibles dominios como
    ejemplo.com o samplelib.com.
    """

    patron = r"\b(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\b"

    return bool(re.search(patron, texto))


def preparar_fragmentos(fragmentos):
    """Genera embeddings por lotes."""

    fragmentos_preparados = []
    total = len(fragmentos)

    print(
        f"Iniciando procesamiento de {total} fragmentos...",
        flush=True
    )

    for inicio in range(0, total, TAMANO_LOTE):

        lote = fragmentos[
            inicio:inicio + TAMANO_LOTE
        ]

        textos = [
            fragmento["texto"]
            for fragmento in lote
        ]

        embeddings = generar_embeddings(textos)

        for fragmento, embedding in zip(lote, embeddings):

            fragmentos_preparados.append({
                "pagina": fragmento["pagina"],
                "texto": fragmento["texto"],
                "embedding": embedding
            })

        print(
            f"Embeddings generados: "
            f"{len(fragmentos_preparados)}/{total}",
            flush=True
        )

    print(
        "Generación de embeddings finalizada.",
        flush=True
    )

    return fragmentos_preparados


def buscar_semanticamente(
    pregunta,
    fragmentos_preparados,
    cantidad=3
):
    """
    Busca fragmentos mediante similitud semántica
    y una señal adicional para consultas sobre URLs.
    """

    embedding_pregunta = generar_embedding(pregunta)

    resultados = []

    pregunta_web = es_pregunta_sobre_web(pregunta)

    for fragmento in fragmentos_preparados:

        similitud = similitud_coseno(
            embedding_pregunta,
            fragmento["embedding"]
        )

        puntaje = similitud

        # Priorizar fragmentos con dominios cuando
        # la pregunta trata sobre un sitio web.
        if pregunta_web and contiene_dominio(
            fragmento["texto"]
        ):
            puntaje += 0.15

        resultados.append({
            "pagina": fragmento["pagina"],
            "texto": fragmento["texto"],
            "similitud": similitud,
            "puntaje_busqueda": puntaje
        })

    resultados.sort(
        key=lambda resultado: resultado["puntaje_busqueda"],
        reverse=True
    )

    return resultados[:cantidad]


if __name__ == "__main__":

    paginas = leer_pdf("documentos/prueba.pdf")

    fragmentos = dividir_en_fragmentos(
        paginas,
        tamano=100,
        superposicion=40
    )

    print("\nPreparando embeddings del documento...")

    fragmentos_preparados = preparar_fragmentos(fragmentos)

    print(
        f"Fragmentos preparados: "
        f"{len(fragmentos_preparados)}"
    )

    pregunta = input(
        "\n¿Qué querés buscar en el PDF? "
    )

    resultados = buscar_semanticamente(
        pregunta,
        fragmentos_preparados,
        cantidad=2
    )

    for resultado in resultados:
        print(
            f"\n--- PÁGINA {resultado['pagina']} ---"
        )
        print(
            f"Similitud: {resultado['similitud']:.3f}"
        )
        print(resultado["texto"])
