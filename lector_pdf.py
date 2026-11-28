
import pymupdf
from pathlib import Path


def leer_pdf(ruta_archivo):
    """
    Lee un documento PDF y extrae el texto
    de cada una de sus páginas.
    """

    ruta = Path(ruta_archivo)

    if not ruta.is_file():
        print(f"No se encontró el archivo: {ruta}")
        return []

    paginas = []

    with pymupdf.open(ruta) as documento:
        for numero, pagina in enumerate(documento, start=1):

            texto = pagina.get_text("text")

            paginas.append({
                "numero": numero,
                "texto": texto
            })

    return paginas


if __name__ == "__main__":

    ruta = "documentos/prueba.pdf"

    paginas = leer_pdf(ruta)

    for pagina in paginas:
        print(f"\n--- PÁGINA {pagina['numero']} ---")
        print(pagina["texto"])
