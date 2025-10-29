import os
import re
import requests
from dotenv import load_dotenv
import random

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
LLAMA_API = "https://api.groq.com/openai/v1/chat/completions"


def obtener_modelo_llama():
    """Selecciona automáticamente el modelo Llama más reciente disponible."""
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    try:
        resp = requests.get("https://api.groq.com/openai/v1/models", headers=headers, timeout=10)
        resp.raise_for_status()
        modelos = [m["id"] for m in resp.json().get("data", [])]
        for preferido in ["llama-4", "llama-3.3", "llama-3.1"]:
            for modelo in modelos:
                if preferido in modelo:
                    print(f"🦙 Usando modelo automáticamente seleccionado: {modelo}")
                    return modelo
        return random.choice(modelos) if modelos else None
    except Exception as e:
        print("⚠️ Error al obtener modelos:", e)
        return None


def generar_preguntas(ciclo, tema):
    """Genera 3 preguntas de opción múltiple con explicación incluida."""
    modelo = obtener_modelo_llama()
    if not modelo:
        return None

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    prompt = (
        f"Genera 3 preguntas de opción múltiple sobre el tema '{tema}' "
        f"para estudiantes técnicos de farmacia del ciclo {ciclo}. "
        "Cada pregunta debe tener el formato:\n"
        "Pregunta 1: ¿Texto?\nA) ...\nB) ...\nC) ...\n"
        "Respuesta correcta: X) ...\nExplicación: ...\n\n"
        "No incluyas introducciones ni textos extra, solo el cuestionario limpio."
    )

    data = {
        "model": modelo,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.5,
        "max_tokens": 900
    }

    try:
        r = requests.post(LLAMA_API, headers=headers, json=data, timeout=30)
        r.raise_for_status()
        texto = r.json()["choices"][0]["message"]["content"]

        texto = re.sub(r"```.*?```", "", texto, flags=re.DOTALL).strip()
        if "Pregunta" not in texto:
            print("⚠️ El modelo no generó preguntas válidas.")
            return None

        return texto

    except Exception as e:
        print("⚠️ Error IA:", e)
        return None
