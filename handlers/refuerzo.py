from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from telegram.helpers import escape_markdown
from utils.generador import generar_resumen_ia, generar_pdf_reporte
from datetime import datetime
import os

# === Estados de conversación ===
CICLO, TEMA, OPCION, CONSULTA = range(4)

# Firestore (inyectado desde farmbot.py)
db = None

# === Temas por ciclo ===
TEMAS_CICLOS = {
    1: ["Anatomía y Fisiología Humana", "Salud Comunitaria y Política del Medicamento",
        "Comunicación Oral e Informática Básica", "Promoción y Prevención de la Salud"],
    2: ["Educación Física y Deportiva", "Toxicología Ocupacional y Ambiental",
        "Normatividad Farmacéutica", "Atención de Urgencias"],
    3: ["Fundamentos de Farmacología", "Farmacoterapia de Enfermedades Agudas",
        "Comunicación Oral en Inglés", "Clasificación de Productos Farmacéuticos"],
    4: ["Farmacología Clínica", "Gestión de Establecimientos Farmacéuticos",
        "Investigación Aplicada", "Salud Pública y Bioética"],
    5: ["Buenas Prácticas de Almacenamiento", "Innovación Tecnológica",
        "Registros de Control Farmacéutico", "Sistemas Informáticos en Farmacia"],
    6: ["Formulación Magistral", "Gestión de Calidad en Farmacia",
        "Emprendimiento Farmacéutico", "Farmacovigilancia y Auditoría"]
}

# === Paso 1: Inicio ===
async def inicio_refuerzo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📚 Has seleccionado *Refuerzo Académico*.\n\n"
        "¿En qué ciclo estás actualmente? (1 a 6)\n"
        "O escribe *tema libre* si deseas preguntar sobre cualquier tema.",
        parse_mode="Markdown"
    )
    return CICLO

# === Paso 2: Seleccionar ciclo ===
async def seleccionar_ciclo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = update.message.text.strip().lower()

    if "libre" in texto:
        context.user_data["tema_libre"] = True
        await update.message.reply_text("🧠 Escribe el tema del que deseas aprender.")
        return TEMA

    try:
        ciclo = int(texto)
        if ciclo < 1 or ciclo > 6:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Ingresa un número válido del 1 al 6 o escribe 'tema libre'.")
        return CICLO

    context.user_data["ciclo"] = ciclo
    temas = TEMAS_CICLOS[ciclo]
    lista_temas = "\n• " + "\n• ".join(temas)
    await update.message.reply_text(
        f"🧠 Estos son los temas del ciclo {ciclo}:{lista_temas}\n\n"
        "✏️ Escribe el nombre del tema que deseas reforzar."
    )
    return TEMA

# === Paso 3: Seleccionar tema ===
async def seleccionar_tema(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tema = update.message.text.strip()
    context.user_data["tema"] = tema
    await update.message.reply_text(
        f"📘 Tema seleccionado: *{tema}*\n\n"
        "¿Deseas un *resumen general* o tienes *algo específico* que quieres saber?",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardMarkup(
            [["Resumen general"], ["Algo específico"]],
            one_time_keyboard=True,
            resize_keyboard=True
        )
    )
    return OPCION

# === Paso 4: Resumen o consulta específica ===
async def opcion_refuerzo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opcion = update.message.text.lower()
    context.user_data["opcion"] = opcion
    tema = context.user_data["tema"]
    user = update.message.from_user
    uid = str(user.id)

    if "resumen" in opcion:
        await update.message.reply_text(f"📖 Generando resumen de *{tema}*... ⏳", parse_mode="Markdown")
        resumen = generar_resumen_ia(f"Explica de forma educativa y resumida el tema: {tema} para estudiantes de farmacia.")
        texto_seguro = escape_markdown(resumen, version=2)

        # Enviar fragmentado si es largo
        for i in range(0, len(texto_seguro), 3800):
            await update.message.reply_text(texto_seguro[i:i+3800], parse_mode="MarkdownV2")

        # Guardar en Firebase
        db.collection("refuerzos").add({
            "usuario_id": uid,
            "nombre": user.first_name,
            "tema": tema,
            "tipo": "resumen",
            "contenido": resumen,
            "fecha": datetime.utcnow()
        })

        await update.message.reply_text("🧾 Se ha guardado tu refuerzo en el historial de Firebase.")
        return ConversationHandler.END

    else:
        await update.message.reply_text("🔍 Escribe lo que deseas saber en específico:")
        return CONSULTA

# === Paso 5: Consulta específica ===
async def consulta_especifica(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    uid = str(user.id)
    tema = context.user_data.get("tema", "tema libre")
    consulta = update.message.text.strip()

    await update.message.reply_text("💡 Procesando tu consulta...")

    explicacion = generar_resumen_ia(
        f"Tema: {tema}\nPregunta: {consulta}\n"
        "Responde como un tutor farmacéutico, con ejemplos, claridad y detalle educativo."
    )

    texto_seguro = escape_markdown(explicacion, version=2)

    # Enviar fragmentado si es largo
    for i in range(0, len(texto_seguro), 3800):
        await update.message.reply_text(f"📘 *Explicación detallada:*\n\n{texto_seguro[i:i+3800]}", parse_mode="MarkdownV2")

    # Guardar en Firestore
    db.collection("refuerzos").add({
        "usuario_id": uid,
        "nombre": user.first_name,
        "tema": tema,
        "tipo": "consulta",
        "consulta": consulta,
        "contenido": explicacion,
        "fecha": datetime.utcnow()
    })

    await update.message.reply_text("🧾 Tu consulta fue guardada en el historial de refuerzos.")
    return ConversationHandler.END

# === Cancelar conversación ===
async def cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Refuerzo académico cancelado.")
    return ConversationHandler.END

# === Generar PDF ===
async def generar_reporte_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    uid = str(user.id)
    nombre = user.first_name

    refuerzos = db.collection("refuerzos").where("usuario_id", "==", uid).stream()
    lista_refuerzos = [
        {"tema": r.to_dict().get("tema", ""), "contenido": r.to_dict().get("contenido", "")}
        for r in refuerzos
    ]

    if not lista_refuerzos:
        await update.message.reply_text("⚠️ No tienes refuerzos registrados aún.")
        return

    ruta_pdf = generar_pdf_reporte(nombre, lista_refuerzos)
    with open(ruta_pdf, "rb") as pdf:
        await update.message.reply_document(pdf, filename=os.path.basename(ruta_pdf))
    await update.message.reply_text("📄 Tu reporte PDF fue generado exitosamente.")

# === Inyección del objeto db ===
def set_db(database):
    """Asigna la instancia global de Firestore desde farmbot.py."""
    global db
    db = database
