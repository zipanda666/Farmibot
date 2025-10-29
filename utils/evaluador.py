import re
from datetime import datetime

class Evaluador:
    def __init__(self, preguntas_por_tema):
        """
        preguntas_por_tema = [
            {"tema": "Toxicología", "texto": "...texto de 3 preguntas..."},
            {"tema": "Normatividad", "texto": "..."}
        ]
        """
        self.temas = []
        self.indice_tema = 0
        self.indice_pregunta = 0
        self.correctas = 0
        self.inicio = datetime.utcnow()
        self.resumen = {}  # Para contar aciertos por tema

        for bloque in preguntas_por_tema:
            tema = bloque["tema"]
            texto = bloque["texto"]
            preguntas = self._extraer_preguntas(texto)
            if preguntas:
                self.temas.append({"tema": tema, "preguntas": preguntas})
                self.resumen[tema] = {"correctas": 0, "total": len(preguntas)}

    def _extraer_preguntas(self, texto):
        """Extrae preguntas y respuestas con explicación y limpia la línea de respuesta correcta."""
        bloques = re.findall(
            r"(Pregunta\s*\d+:.*?(?:Explicación\s*:.*?)(?=(?:\nPregunta\s*\d+:|$)))",
            texto, re.IGNORECASE | re.DOTALL
        )
        preguntas = []
        for b in bloques:
            match = re.search(r"Respuesta\s*correcta\s*:\s*([ABC])", b, re.IGNORECASE)
            correcta = match.group(1).upper() if match else None

            exp = re.search(r"Explicación\s*:\s*(.*)", b, re.IGNORECASE | re.DOTALL)
            explicacion = exp.group(1).strip() if exp else "Sin explicación."

            # 🔹 Elimina las líneas de “Respuesta correcta” y “Explicación” antes de mostrar al usuario
            enunciado = re.sub(r"Respuesta\s*correcta\s*:.*", "", b, flags=re.IGNORECASE | re.DOTALL)
            enunciado = re.sub(r"Explicación\s*:.*", "", enunciado, flags=re.IGNORECASE | re.DOTALL).strip()

            # Limpieza estética
            enunciado = re.sub(r"\n{3,}", "\n\n", enunciado)
            preguntas.append({
                "texto": enunciado,
                "correcta": correcta,
                "explicacion": explicacion
            })
        return preguntas

    def tema_actual(self):
        if self.indice_tema < len(self.temas):
            return self.temas[self.indice_tema]["tema"]
        return None

    def siguiente_pregunta(self):
        """Devuelve la siguiente pregunta sin mostrar la respuesta correcta aún."""
        if self.indice_tema >= len(self.temas):
            return None

        tema_data = self.temas[self.indice_tema]
        if self.indice_pregunta < len(tema_data["preguntas"]):
            p = tema_data["preguntas"][self.indice_pregunta]
            return f"📘 *Tema:* {tema_data['tema']}\n\n❓ {p['texto']}"
        return None

    def verificar_respuesta(self, respuesta):
        """Evalúa la respuesta del usuario y muestra feedback con explicación."""
        tema_data = self.temas[self.indice_tema]
        tema = tema_data["tema"]
        p = tema_data["preguntas"][self.indice_pregunta]
        self.indice_pregunta += 1

        correcta = p["correcta"]
        respuesta_usuario = respuesta.strip().upper()

        if respuesta_usuario.startswith(correcta):
            self.correctas += 1
            self.resumen[tema]["correctas"] += 1
            feedback = f"✅ Correcto.\n💡 {p['explicacion']}"
        else:
            feedback = f"❌ Incorrecto. La respuesta correcta era {correcta}.\n💡 {p['explicacion']}"

        # Cambia de tema si terminó las preguntas del actual
        if self.indice_pregunta >= len(tema_data["preguntas"]):
            self.indice_tema += 1
            self.indice_pregunta = 0

        return feedback

    def hay_mas_preguntas(self):
        return self.indice_tema < len(self.temas)

    def resultado_final(self):
        """Devuelve puntaje, nivel, tiempo y resumen por tema."""
        total = sum(len(t["preguntas"]) for t in self.temas)
        tiempo = (datetime.utcnow() - self.inicio).seconds
        puntaje = round((self.correctas / total) * 100, 1) if total > 0 else 0

        if puntaje >= 90:
            nivel = "Avanzado"
        elif puntaje >= 70:
            nivel = "Intermedio"
        elif puntaje >= 50:
            nivel = "Básico"
        else:
            nivel = "Nulo"

        resumen_temas = "\n".join(
            [f"• {tema}: {datos['correctas']}/{datos['total']} correctas"
             for tema, datos in self.resumen.items()]
        )

        return puntaje, nivel, tiempo, resumen_temas
    
