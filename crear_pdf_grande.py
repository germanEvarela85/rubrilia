
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from pathlib import Path

ruta = Path("documentos/empresa_demo.pdf")
ruta.parent.mkdir(exist_ok=True)

paginas = [
    ("Presentación", "La empresa Andina Digital fue fundada en Cordoba en 2018."),
    ("Servicios", "Andina Digital ofrece desarrollo web, automatizacion y analisis de datos."),
    ("Precios", "El servicio de mantenimiento mensual cuesta 85000 pesos."),
    ("Horarios", "La atencion al publico es de lunes a viernes de 9 a 18 horas."),
    ("Personal", "La responsable del area de tecnologia es Laura Martinez."),
    ("Ubicación", "La oficina principal se encuentra en la ciudad de Cordoba, Argentina."),
    ("Contrataciones", "Los clientes deben abonar un anticipo del 30 por ciento."),
    ("Soporte", "El soporte tecnico responde consultas dentro de las 24 horas habiles."),
    ("Cancelaciones", "Los contratos pueden cancelarse con 15 dias de anticipacion."),
    ("Contacto", "El correo de contacto es consultas@andina-ejemplo.com."),
]

pdf = canvas.Canvas(str(ruta), pagesize=A4)

for numero, (titulo, contenido) in enumerate(paginas, start=1):
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 780, f"Pagina {numero}: {titulo}")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, 740, contenido)

    pdf.showPage()

pdf.save()

print(f"PDF creado correctamente: {ruta}")
print(f"Total de paginas: {len(paginas)}")
