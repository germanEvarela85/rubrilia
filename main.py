
import json
from time import perf_counter
from urllib import request, error

from lector_pdf import leer_pdf
from fragmentador import dividir_en_fragmentos
from buscador_semantico import preparar_fragmentos, buscar_semanticamente


URL_OLLAMA = "http://localhost:11434/api/chat"
MODELO = "gemma3:1b"




def consultar_ia(mensajes):
    """Envía una conversación a Gemma mediante Ollama."""

    
    datos = {
        "model": MODELO,
        "messages": mensajes,
        "stream": False,
        "options": {
            "num_ctx": 1024,
            "num_predict": 80
        }
    }


    solicitud = request.Request(
        URL_OLLAMA,
        data=json.dumps(datos).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    inicio = perf_counter()

    try:
        with request.urlopen(
            solicitud,
            timeout=180
        ) as respuesta:
            resultado = json.load(respuesta)

    finally:
        duracion = perf_counter() - inicio

        print(
            f"[OLLAMA] Tiempo total: {duracion:.2f} segundos",
            flush=True
        )

    # Ollama informa los tiempos en nanosegundos.
    carga = resultado.get("load_duration", 0) / 1_000_000_000

    lectura = resultado.get("prompt_eval_duration", 0) / 1_000_000_000

    generacion = resultado.get("eval_duration", 0) / 1_000_000_000

    tokens = resultado.get("eval_count", 0)

    print(f"[OLLAMA] Carga del modelo: {carga:.2f} s")
    print(f"[OLLAMA] Lectura del contexto: {lectura:.2f} s")
    print(f"[OLLAMA] Generación de respuesta: {generacion:.2f} s")
    print(f"[OLLAMA] Tokens generados: {tokens}", flush=True)

    if generacion > 0:
        velocidad = tokens / generacion
        print(
            f"[OLLAMA] Velocidad: {velocidad:.2f} tokens/segundo",
            flush=True
        )

    return resultado["message"]["content"]




def main():
    print("\n=== DOCUMIND AI ===")
    print("Asistente documental con búsqueda semántica")
    print("Escribí 'salir' para terminar.\n")

    # PASO 1: Leer el documento PDF
    ruta_pdf = "documentos/empresa_demo.pdf"
    paginas = leer_pdf(ruta_pdf)

    if not paginas:
        print("No se pudo leer el PDF.")
        return

    # PASO 2: Dividir el documento en fragmentos
    fragmentos = dividir_en_fragmentos(
        paginas,
        tamano=500,
        superposicion=100
    )

    print(f"Documento cargado: {ruta_pdf}")
    print(f"Páginas procesadas: {len(paginas)}")
    print(f"Fragmentos generados: {len(fragmentos)}")

    # PASO 3: Preparar embeddings una sola vez
    print("\nPreparando embeddings del documento...")

    fragmentos_preparados = preparar_fragmentos(fragmentos)

    print("Embeddings preparados correctamente.")

    # PASO 4: Iniciar el chat
    while True:
        pregunta = input("\nVos: ").strip()

        if pregunta.lower() == "salir":
            print("¡Hasta pronto!")
            break

        if not pregunta:
            continue

        try:
            print("\nBuscando información por significado...")

            # PASO 5: Buscar utilizando los embeddings preparados
            resultados = buscar_semanticamente(
                pregunta,
                fragmentos_preparados,
                cantidad=3
            )

            if not resultados:
                print("DOCUMIND: No encontré información.")
                continue

            # PASO 6: Preparar el contexto
            contexto = "\n\n".join(
                f"Página {resultado['pagina']}:\n{resultado['texto']}"
                for resultado in resultados
            )

            # Mostrar la información recuperada
            print("\n--- INFORMACIÓN ENCONTRADA ---")
            print(contexto)
            print("------------------------------\n")

            # PASO 7: Preparar las instrucciones para Gemma
            mensajes = [
                {
                    "role": "system",
                    "content": (
                        "Sos un asistente que responde preguntas sobre documentos. "
                        "Respondé siempre en español y de forma breve. "
                        "Tu tarea es encontrar la respuesta en el texto proporcionado. "
                        "Las preguntas pueden usar palabras diferentes a las del documento. "
                        "Por ejemplo, si preguntan cuánto hay que pagar para participar "
                        "y el documento indica un precio de inscripción, ese precio "
                        "es la información relevante para responder. "
                        "No inventes información que no figure en el documento. "
                        "Si la respuesta está en el texto, respondé directamente. "
                        "Si no está, indicá que no encontraste esa información. "
                        "Mencioná la página de origen cuando corresponda."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"DOCUMENTO:\n{contexto}\n\n"
                        f"PREGUNTA:\n{pregunta}"
                    )
                }
            ]

            # PASO 8: Consultar a Gemma
            print("Gemma está pensando...\n")

            respuesta = consultar_ia(mensajes)

            print(f"DOCUMIND: {respuesta}")

        except (error.URLError, TimeoutError, KeyError) as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()
