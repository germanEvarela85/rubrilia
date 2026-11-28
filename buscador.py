
import re
import unicodedata

from lector_pdf import leer_pdf
from fragmentador import dividir_en_fragmentos


def normalizar(texto):
    """Convierte el texto a minúsculas y elimina tildes."""

    texto = texto.lower()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return texto


def buscar_fragmentos(pregunta, fragmentos, cantidad=2):
    """
    Busca los fragmentos que comparten más palabras
    con la pregunta.
    """

    palabras_pregunta = set(
        re.findall(r"\w+", normalizar(pregunta))
    )

    palabras_comunes = {
        "que", "como", "cuanto", "cual", "donde",
        "el", "la", "los", "las", "de", "del",
        "en", "un", "una", "es", "se", "por",
        "para", "y", "a"
    }

    palabras_pregunta -= palabras_comunes

    resultados = []

    for fragmento in fragmentos:

        palabras_texto = set(
            re.findall(r"\w+", normalizar(fragmento["texto"]))
        )

        puntuacion = len(
            palabras_pregunta.intersection(palabras_texto)
        )

        if puntuacion > 0:
            resultados.append({
                "pagina": fragmento["pagina"],
                "texto": fragmento["texto"],
                "puntuacion": puntuacion
            })

    resultados.sort(
        key=lambda resultado: resultado["puntuacion"],
        reverse=True
    )

    return resultados[:cantidad]


if __name__ == "__main__":

    paginas = leer_pdf("documentos/prueba.pdf")
    fragmentos = dividir_en_fragmentos(paginas, tamano=100)

    pregunta = input("\n¿Qué querés buscar en el PDF? ")

    resultados = buscar_fragmentos(pregunta, fragmentos)

    if not resultados:
        print("\nNo se encontraron fragmentos relacionados.")

    for resultado in resultados:
        print(f"\n--- PÁGINA {resultado['pagina']} ---")
        print(f"Coincidencias: {resultado['puntuacion']}")
        print(resultado["texto"])
