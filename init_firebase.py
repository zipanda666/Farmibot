import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime
from dotenv import load_dotenv
import os, json, base64

# === CARGAR FIREBASE DESDE ENV ===
load_dotenv()
firebase_key_b64 = os.getenv("FIREBASE_KEY_BASE64")
firebase_key_json = base64.b64decode(firebase_key_b64).decode("utf-8")
cred_dict = json.loads(firebase_key_json)
cred = credentials.Certificate(cred_dict)
firebase_admin.initialize_app(cred)
db = firestore.client()

# === COLECCIONES INICIALES ===
ciclos_data = {
    "1": ["Anatomía", "Botánica", "Bioquímica"],
    "2": ["Farmacología I", "Toxicología", "Microbiología"],
    "3": ["Farmacología II", "Química farmacéutica"],
    "4": ["Farmacia hospitalaria", "Parasitología"],
    "5": ["Farmacognosia", "Legislación farmacéutica"],
    "6": ["Gestión farmacéutica", "Prácticas preprofesionales"]
}

for ciclo, temas in ciclos_data.items():
    db.collection("ciclos").document(ciclo).set({"temas": temas})
print("✅ Ciclos creados correctamente")

preguntas_data = [
    {"tema": "Farmacología I", "pregunta": "¿Qué es un fármaco agonista?",
     "opciones": ["Activa un receptor", "Bloquea un receptor", "No tiene efecto"], "respuesta": "Activa un receptor"},
    {"tema": "Toxicología", "pregunta": "¿Qué órgano realiza la detoxificación principal?",
     "opciones": ["Riñón", "Hígado", "Pulmones"], "respuesta": "Hígado"}
]

for p in preguntas_data:
    db.collection("preguntas").add(p)
print("✅ Preguntas iniciales cargadas")

db.collection("admins").document("admin1").set({
    "nombre": "Profesor Carlos",
    "correo": "carlos@aoe.edu.pe",
    "rol": "superadmin"
})
print("✅ Admin inicial creado")

db.collection("usuarios").document("1234567890").set({
    "nombre": "Luis Ramirez",
    "telefono": "+51987654321",
    "telegram_id": "1234567890",
    "ciclo": "3",
    "nivel_conocimiento": "intermedio",
    "temas_reforzados": {"farmacología": 85, "toxicología": 60},
    "fecha_ultimo_test": datetime.utcnow(),
    "promedio_general": 73.5,
    "estado": "activo",
    "busquedas_practicas": ["Botica San Martín"],
    "creado_en": datetime.utcnow()
})
print("✅ Usuario de prueba agregado")
