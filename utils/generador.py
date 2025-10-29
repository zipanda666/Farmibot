from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch
from telegram.helpers import escape_markdown
import os
import random
import requests
from datetime import datetime
# === API de Groq ===
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
LLAMA_API = "https://api.groq.com/openai/v1/chat/completions"
MODELOS_LLAMA = [
    "meta-llama/llama-4-maverick-17b-128e-instruct",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "llama-3.3-70b-versatile"
]

def generar_resumen_ia(prompt: str):
    """Genera una respuesta con Groq (modelo LLaMA)."""
    if not GROQ_API_KEY:
        return "⚠️ Falta la variable de entorno GROQ_API_KEY."

    modelo = random.choice(MODELOS_LLAMA)
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": modelo,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 800
    }

    try:
        r = requests.post(LLAMA_API, headers=headers, json=data, timeout=40)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"⚠️ Error al conectar con Groq: {e}"

def generar_pdf_reporte(nombre, refuerzos):
    """
    Genera un PDF bien formateado, con una página por cada tema reforzado.
    """
    carpeta = "reportes_pdf"
    os.makedirs(carpeta, exist_ok=True)
    archivo_pdf = os.path.join(carpeta, f"reporte_refuerzo_{nombre}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")

    # Configuración del documento
    doc = SimpleDocTemplate(
        archivo_pdf,
        pagesize=letter,
        rightMargin=60,
        leftMargin=60,
        topMargin=60,
        bottomMargin=50
    )

    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle('Titulo', parent=estilos['Heading1'], fontSize=18, spaceAfter=14)
    subtitulo = ParagraphStyle('Subtitulo', parent=estilos['Heading2'], fontSize=14, spaceAfter=10)
    cuerpo = ParagraphStyle('Cuerpo', parent=estilos['Normal'], fontSize=11, leading=16, spaceAfter=12)

    elementos = []

    # Portada
    elementos.append(Paragraph("📘 Reporte de Refuerzo Académico", titulo))
    elementos.append(Spacer(1, 12))
    elementos.append(Paragraph(f"<b>Estudiante:</b> {nombre}", cuerpo))
    elementos.append(Paragraph(f"<b>Fecha de generación:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", cuerpo))
    elementos.append(Spacer(1, 20))
    elementos.append(Paragraph("Este reporte contiene los temas reforzados durante tus sesiones de aprendizaje con FarmiBot IA.", cuerpo))
    elementos.append(PageBreak())

    # Cada refuerzo en su propia sección
    for i, ref in enumerate(refuerzos, 1):
        tema = ref.get("tema", "Tema sin nombre")
        contenido = ref.get("contenido", "Sin contenido disponible").replace("\n", "<br/>")

        elementos.append(Paragraph(f"Tema {i}: {tema}", subtitulo))
        elementos.append(Paragraph(contenido, cuerpo))

        # Añadir salto de página entre temas
        if i < len(refuerzos):
            elementos.append(PageBreak())

    doc.build(elementos)
    return archivo_pdf
