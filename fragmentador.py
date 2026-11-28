
from lector_pdf import leer_pdf


def dividir_en_fragmentos(paginas, tamano=500, superposicion=100):
    """
    Divide el texto en fragmentos con palabras completas.
    Conserva la página y repite parte del texto anterior.
    """

    if tamano <= 0:
        raise ValueError("El tamaño debe ser mayor que cero.")

    if not 0 <= superposicion < tamano:
        raise ValueError(
            "La superposición debe ser menor que el tamaño."
        )

    fragmentos = []

    for pagina in paginas:
        palabras = pagina["texto"].split()
        inicio = 0

        while inicio < len(palabras):
            fin = inicio
            longitud = 0

            while fin < len(palabras):
                palabra = palabras[fin]
                espacio = 1 if fin > inicio else 0

                if longitud + espacio + len(palabra) > tamano and fin > inicio:
                    break

                longitud += espacio + len(palabra)
                fin += 1

            texto = " ".join(palabras[inicio:fin])

            fragmentos.append({
                "pagina": pagina["numero"],
                "texto": texto
            })

            if fin >= len(palabras):
                break

            # Retrocedemos para compartir parte del contexto.
            nuevo_inicio = fin
            caracteres = 0

            while nuevo_inicio > inicio + 1:
                palabra = palabras[nuevo_inicio - 1]

                if caracteres + len(palabra) > superposicion:
                    break

                caracteres += len(palabra) + 1
                nuevo_inicio -= 1

            inicio = nuevo_inicio

    return fragmentos


if __name__ == "__main__":

    paginas = leer_pdf("documentos/prueba.pdf")

    fragmentos = dividir_en_fragmentos(
        paginas,
        tamano=100,
        superposicion=40
    )

    print(f"\nFragmentos generados: {len(fragmentos)}")

    for numero, fragmento in enumerate(fragmentos, start=1):
        print(f"\n--- FRAGMENTO {numero} ---")
        print(f"Página: {fragmento['pagina']}")
        print(fragmento["texto"])
