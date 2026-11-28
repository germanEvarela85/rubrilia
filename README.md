
# RUBRILIA

### Inteligencia documental con Python, Django y Ollama

RUBRILIA es una aplicación web que permite consultar
documentos PDF mediante inteligencia artificial local.

El sistema utiliza recuperación aumentada por generación
(RAG) para buscar información relevante dentro de los
archivos y generar respuestas basadas en su contenido.

## Funcionalidades

- Registro e inicio de sesión.
- Biblioteca personal de documentos PDF.
- Carga y procesamiento de archivos.
- Extracción de texto por páginas.
- Fragmentación y generación de embeddings.
- Búsqueda semántica de información.
- Preguntas y respuestas mediante IA local.
- Consulta de varios documentos simultáneamente.
- Historial de conversaciones.
- Referencias a páginas y documentos consultados.
- Compartir archivos entre usuarios.
- Gestión de permisos de lectura.
- Cola de procesamiento de documentos.
- Interfaz adaptable a dispositivos móviles.

## Tecnologías

- Python
- Django 5.2
- SQLite
- Ollama
- Gemma 3
- EmbeddingGemma
- PyMuPDF
- HTML, CSS y JavaScript

## Instalación local

Clonar el repositorio:

```bash
git clone https://github.com/TU_USUARIO/rubrilia.git
cd rubrilia
```

Crear y activar el entorno virtual:

```bash
python3 -m venv venv
source venv/bin/activate
```

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

Crear un archivo `.env` tomando `.env.example`
como referencia.

Generar una clave de Django:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Colocar esa clave en `DJANGO_SECRET_KEY`
dentro del archivo `.env`.

Aplicar migraciones:

```bash
python manage.py migrate
```

Instalar Ollama y descargar los modelos:

```bash
ollama pull gemma3:1b
ollama pull embeddinggemma
```

Ejecutar Django:

```bash
python manage.py runserver
```

Para procesar la cola de documentos, iniciar
otro terminal con el entorno virtual activado:

```bash
python manage.py procesar_cola
```

Abrir en el navegador:

http://127.0.0.1:8000/

## Pruebas

Ejecutar:

```bash
python manage.py test
```

El proyecto cuenta con 37 pruebas automatizadas
aprobadas en la última ejecución verificada.

## Privacidad

RUBRILIA utiliza modelos locales mediante Ollama.

La base de datos, los documentos de los usuarios
y las variables de entorno no se incluyen
en el repositorio.

## Estado del proyecto

Proyecto en desarrollo.

El procesamiento y la generación de respuestas
dependen de los recursos disponibles en el equipo
donde se ejecuta Ollama.

## Autor

Desarrollo personal en Python y Django.
