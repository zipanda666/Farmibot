import logging, random, os, base64, io
from datetime import datetime
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters, ConversationHandler
)
from firebase_admin import credentials, firestore, initialize_app
from dotenv import load_dotenv
import matplotlib.pyplot as plt

from ciclos import CICLOS
from utils.ia import generar_preguntas
from utils.evaluador import Evaluador
from handlers import refuerzo
from modules.computrabajo import buscar_trabajos_computrabajo, formatear_trabajos_telegram

# === CONFIGURACIÓN ===
load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
FIREBASE_KEY_BASE64 = os.getenv("FIREBASE_KEY_BASE64")

cred_json = os.path.expanduser("firebase_key.json")
if FIREBASE_KEY_BASE64:
    with open(cred_json, "w") as f:
        f.write(base64.b64decode(FIREBASE_KEY_BASE64).decode("utf-8"))

cred = credentials.Certificate(cred_json)
initialize_app(cred)
db = firestore.client()
refuerzo.set_db(db)

logging.basicConfig(level=logging.INFO)
evaluadores = {}

# === /start con banner ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    banner_path = "assets/banner_farmabot.png"

    keyboard = [
        [
            InlineKeyboardButton("🧠 Verificar conocimientos", callback_data="verificar"),
            InlineKeyboardButton("📘 Refuerzo académico", callback_data="refuerzo")
        ],
        [
            InlineKeyboardButton("📊 Estadísticas", callback_data="estadisticas"),
            InlineKeyboardButton("🧾 Generar reporte PDF", callback_data="reporte")
        ],
        [
            InlineKeyboardButton("💼 Buscar trabajo", callback_data="trabajo")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    caption = (
        f"👋 ¡Hola {user.first_name or 'estudiante'}!\n\n"
        "Soy *Farmabot IA*, tu tutor virtual de farmacia 🧪\n"
        "Selecciona una opción para comenzar:"
    )

    if os.path.exists(banner_path):
        with open(banner_path, "rb") as banner:
            await update.message.reply_photo(
                photo=banner,
                caption=caption,
                parse_mode="Markdown",
                reply_markup=reply_markup
            )
    else:
        await update.message.reply_text(
            caption, parse_mode="Markdown", reply_markup=reply_markup
        )

# === CALLBACK HANDLER ===
async def handle_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    await query.answer()

    if data == "verificar":
        await query.message.reply_text("📘 ¿En qué ciclo estás actualmente? (1 a 6)")
        context.user_data["estado"] = "esperando_ciclo"

    elif data == "refuerzo":
        await query.message.reply_text("🔁 Iniciando modo refuerzo...")
        await refuerzo.inicio_refuerzo(update, context)

    elif data == "estadisticas":
        await generar_estadisticas(update, context)

    elif data == "reporte":
        await refuerzo.generar_reporte_pdf(update, context)

    elif data == "trabajo":
        await buscar_trabajo(update, context)

# === BUSQUEDA DE TRABAJO ===
async def buscar_trabajo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_chat.send_message("🔍 ¿Qué tipo de trabajo estás buscando?")
    context.user_data["estado"] = "esperando_busqueda"

async def procesar_busqueda_trabajo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    termino = update.message.text.strip()
    await update.message.reply_text(f"Buscando ofertas de *{termino}* en Computrabajo...", parse_mode="Markdown")
    trabajos = buscar_trabajos_computrabajo(termino)
    respuesta = formatear_trabajos_telegram(trabajos)
    await update.message.reply_text(respuesta, parse_mode="Markdown", disable_web_page_preview=True)
    context.user_data["estado"] = None

# === MENSAJES PRINCIPALES ===
async def mensaje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    texto = update.message.text.strip().lower()
    uid = str(user.id)

    if context.user_data.get("estado") == "esperando_busqueda":
        await procesar_busqueda_trabajo(update, context)
        return

    # === Crear usuario si no existe ===
    user_ref = db.collection("usuarios").document(uid)
    data = user_ref.get().to_dict() or {}
    if not data:
        user_ref.set({
            "nombre": user.first_name,
            "telegram_id": uid,
            "creado_en": datetime.utcnow()
        })

    estado = context.user_data.get("estado")

    # === Iniciar Evaluación ===
    if "verificar" in texto:
        await update.message.reply_text("📘 ¿En qué ciclo estás actualmente? (1 a 6)")
        context.user_data["estado"] = "esperando_ciclo"
        return

    elif texto.isdigit() and estado == "esperando_ciclo":
        ciclo = texto
        if ciclo not in CICLOS:
            await update.message.reply_text("⚠️ Ingresa un ciclo válido (1 al 6).")
            return

        temas = random.sample(CICLOS[ciclo], k=min(4, len(CICLOS[ciclo])))

        await update.message.reply_text(
            f"🧠 Se seleccionarán aleatoriamente 4 temas del ciclo {ciclo}:\n" +
            "\n".join(f"• {t}" for t in temas) + "\n\n🧪 Generando tus preguntas..."
        )

        preguntas_temas = []
        for tema in temas:
            texto_p = generar_preguntas(ciclo, tema)
            if texto_p:
                preguntas_temas.append({"tema": tema, "texto": texto_p})
            else:
                await update.message.reply_text(f"⚠️ No se generaron preguntas para el tema: {tema}")

        if not preguntas_temas:
            await update.message.reply_text("⚠️ No se generaron preguntas válidas, intenta nuevamente.")
            return

        ev = Evaluador(preguntas_temas)
        evaluadores[uid] = ev
        context.user_data["estado"] = "evaluando"

        primera = ev.siguiente_pregunta()
        await update.message.reply_text(primera, parse_mode="Markdown")
        return

    # === Evaluando respuestas ===
    elif estado == "evaluando" and uid in evaluadores:
        ev = evaluadores[uid]
        feedback = ev.verificar_respuesta(texto)
        await update.message.reply_text(feedback, parse_mode="Markdown")

        if ev.hay_mas_preguntas():
            siguiente = ev.siguiente_pregunta()
            await update.message.reply_text(siguiente, parse_mode="Markdown")
        else:
            puntaje, nivel, tiempo, resumen_temas = ev.resultado_final()
            await update.message.reply_text(
                f"🏁 *Evaluación completada*\n"
                f"Puntaje: {puntaje}%\n"
                f"Nivel estimado: *{nivel}*\n"
                f"⏱️ Tiempo total: {tiempo} segundos\n\n"
                f"📊 *Resumen por tema:*\n{resumen_temas}",
                parse_mode="Markdown"
            )

            db.collection("historial").add({
                "usuario_id": uid,
                "nombre": user.first_name,
                "puntaje": puntaje,
                "nivel": nivel,
                "tiempo": tiempo,
                "fecha": datetime.utcnow()
            })
            context.user_data["estado"] = None
            del evaluadores[uid]

# === ESTADÍSTICAS ===
async def generar_estadisticas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = str(user.id)
    nombre = user.first_name

    await update.effective_chat.send_message("📊 Generando tus estadísticas, por favor espera...")

    docs = db.collection("historial").where("usuario_id", "==", uid).stream()
    historial = [d.to_dict() for d in docs]

    if not historial:
        await update.effective_chat.send_message("⚠️ No tienes evaluaciones registradas todavía.")
        return

    ciclos = {}
    for h in historial:
        ciclo = h.get("nivel", "Sin ciclo")
        puntaje = h.get("puntaje", 0)
        ciclos.setdefault(ciclo, []).append(puntaje)

    promedios = {c: sum(p)/len(p) for c, p in ciclos.items()}

    fig, ax = plt.subplots(figsize=(6, 4))
    ciclos_labels = list(promedios.keys())
    puntajes = list(promedios.values())

    ax.bar(ciclos_labels, puntajes, color="skyblue")
    ax.set_ylim(0, 100)
    ax.set_title(f"📈 Rendimiento académico de {nombre}")
    ax.set_ylabel("Puntaje promedio (%)")
    ax.set_xlabel("Nivel / Ciclo")
    ax.grid(True, linestyle="--", alpha=0.5)

    img_bytes = io.BytesIO()
    plt.tight_layout()
    plt.savefig(img_bytes, format="png")
    img_bytes.seek(0)
    plt.close()

    await update.effective_chat.send_photo(photo=img_bytes, caption=f"📊 Rendimiento promedio de {nombre}")

# === MAIN ===
def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_menu_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, mensaje))

    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^Refuerzo académico$"), refuerzo.inicio_refuerzo)],
        states={
            refuerzo.CICLO: [MessageHandler(filters.TEXT & ~filters.COMMAND, refuerzo.seleccionar_ciclo)],
            refuerzo.TEMA: [MessageHandler(filters.TEXT & ~filters.COMMAND, refuerzo.seleccionar_tema)],
            refuerzo.OPCION: [MessageHandler(filters.TEXT & ~filters.COMMAND, refuerzo.opcion_refuerzo)],
            refuerzo.CONSULTA: [MessageHandler(filters.TEXT & ~filters.COMMAND, refuerzo.consulta_especifica)],
        },
        fallbacks=[MessageHandler(filters.Regex("^Cancelar$"), refuerzo.cancelar)]
    ))

    print("🤖 Farmabot IA ejecutándose...")
    app.run_polling()

if __name__ == "__main__":
    main()
