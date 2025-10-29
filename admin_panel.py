import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv
import os, json, base64
import pandas as pd
import matplotlib.pyplot as plt

# === CONFIGURACIÓN ===
st.set_page_config(page_title="Panel Admin Farmabot IA", layout="wide")

load_dotenv()
firebase_key_b64 = os.getenv("FIREBASE_KEY_BASE64")

if not firebase_key_b64:
    st.error("⚠️ No se encontró FIREBASE_KEY_BASE64 en .env")
    st.stop()

firebase_key_json = base64.b64decode(firebase_key_b64).decode("utf-8")
cred_dict = json.loads(firebase_key_json)
if not firebase_admin._apps:
    cred = credentials.Certificate(cred_dict)
    firebase_admin.initialize_app(cred)
db = firestore.client()

# === SIDEBAR ===
st.sidebar.title("🧠 Panel Administrador")
menu = st.sidebar.radio("Menú", ["📊 Dashboard", "🧾 Usuarios", "📚 Banco de Preguntas", "➕ Registrar Ciclo/Temas"])

# === DASHBOARD ===
if menu == "📊 Dashboard":
    st.title("📊 Estadísticas Generales — Farmabot IA")

    # Contar datos globales
    total_usuarios = len(list(db.collection("usuarios").stream()))
    total_historial = len(list(db.collection("historial").stream()))
    total_preguntas = len(list(db.collection("preguntas").stream()))

    col1, col2, col3 = st.columns(3)
    col1.metric("👥 Total Usuarios", total_usuarios)
    col2.metric("🧪 Evaluaciones Realizadas", total_historial)
    col3.metric("❓ Preguntas Registradas", total_preguntas)

    # Datos de rendimiento
    docs = db.collection("historial").stream()
    data = [d.to_dict() for d in docs]
    if data:
        df = pd.DataFrame(data)
        df["fecha"] = pd.to_datetime(df["fecha"])
        promedio = df["puntaje"].mean()

        st.markdown(f"### Promedio general de rendimiento: **{promedio:.1f}%**")

        # Gráfico de rendimiento por nivel
        graf_data = df.groupby("nivel")["puntaje"].mean().sort_values(ascending=False)
        fig, ax = plt.subplots()
        graf_data.plot(kind="bar", color="skyblue", ax=ax)
        ax.set_ylabel("Puntaje promedio (%)")
        ax.set_title("Rendimiento promedio por nivel")
        st.pyplot(fig)
    else:
        st.info("No hay evaluaciones registradas aún.")

# === USUARIOS ===
elif menu == "🧾 Usuarios":
    st.title("👥 Usuarios registrados")
    usuarios_ref = db.collection("usuarios").stream()
    usuarios = [u.to_dict() for u in usuarios_ref]

    if not usuarios:
        st.warning("No hay usuarios registrados todavía.")
    else:
        df_users = pd.DataFrame(usuarios)
        st.dataframe(df_users, use_container_width=True)

        selected_user = st.selectbox("Selecciona un usuario para ver detalles", df_users["nombre"])
        user_data = next(u for u in usuarios if u["nombre"] == selected_user)
        user_id = user_data.get("telegram_id")

        st.subheader(f"📈 Estadísticas de {selected_user}")
        historial = db.collection("historial").where("usuario_id", "==", user_id).stream()
        hist_data = [h.to_dict() for h in historial]

        if not hist_data:
            st.info("Este usuario aún no tiene evaluaciones.")
        else:
            df_hist = pd.DataFrame(hist_data)
            df_hist["fecha"] = pd.to_datetime(df_hist["fecha"])
            st.dataframe(df_hist[["fecha", "nivel", "puntaje", "tiempo"]])

            # Promedio del usuario
            prom_user = df_hist["puntaje"].mean()
            st.metric("Promedio de Puntaje", f"{prom_user:.1f}%")

            # Gráfico
            fig, ax = plt.subplots()
            ax.plot(df_hist["fecha"], df_hist["puntaje"], marker="o")
            ax.set_title("Evolución del Puntaje")
            ax.set_xlabel("Fecha")
            ax.set_ylabel("Puntaje (%)")
            ax.grid(True)
            st.pyplot(fig)

# === BANCO DE PREGUNTAS ===
elif menu == "📚 Banco de Preguntas":
    st.title("📚 Banco de Preguntas")
    preguntas_ref = db.collection("preguntas").stream()
    preguntas = [p.to_dict() for p in preguntas_ref]

    if preguntas:
        df_preguntas = pd.DataFrame(preguntas)
        st.dataframe(df_preguntas, use_container_width=True)
    else:
        st.info("Aún no hay preguntas registradas.")

    with st.expander("➕ Agregar nueva pregunta"):
        tema = st.text_input("Tema")
        pregunta = st.text_area("Pregunta")
        respuesta = st.text_input("Respuesta correcta")
        if st.button("Guardar pregunta"):
            if tema and pregunta and respuesta:
                db.collection("preguntas").add({"tema": tema, "pregunta": pregunta, "respuesta": respuesta})
                st.success("✅ Pregunta agregada correctamente.")
                st.experimental_rerun()
            else:
                st.warning("Completa todos los campos antes de guardar.")

# === REGISTRAR CICLOS Y TEMAS ===
elif menu == "➕ Registrar Ciclo/Temas":
    st.title("📘 Registrar Ciclos y Temas")
    ciclo = st.text_input("Número de ciclo")
    tema = st.text_input("Tema nuevo")

    if st.button("Agregar tema"):
        if ciclo and tema:
            db.collection("ciclos").document(ciclo).set({"tema": tema}, merge=True)
            st.success(f"Tema '{tema}' agregado al ciclo {ciclo}")
        else:
            st.warning("Completa ambos campos antes de continuar.")
