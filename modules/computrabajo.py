# modules/computrabajo.py
import requests
from bs4 import BeautifulSoup

def buscar_trabajos_computrabajo(palabra_clave: str, ubicacion: str = "pe", limite: int = 5):
    """
    Busca ofertas de trabajo en Computrabajo según palabra clave.
    :param palabra_clave: término de búsqueda (ej: 'farmaceutico')
    :param ubicacion: dominio del país (pe, ar, mx, cl, etc.)
    :param limite: número máximo de resultados a devolver
    :return: lista de dicts con titulo, empresa, ubicacion y link
    """
    url = f"https://www.computrabajo.com.{ubicacion}/trabajo-de-{palabra_clave.replace(' ', '-')}"
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; FarmiBot/1.0; +https://github.com/tu-proyecto)"
    }

    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code != 200:
            return []

        soup = BeautifulSoup(r.text, "html.parser")
        ofertas = soup.select("article.box_offer")
        trabajos = []

        for oferta in ofertas[:limite]:
            titulo = oferta.select_one("a.js-o-link.fc_base")
            empresa = oferta.select_one("a.fc_base.mt_5")
            ubic = oferta.select_one("p.fs16.fc_base.mt_10")

            if not titulo:
                continue

            trabajos.append({
                "titulo": titulo.get_text(strip=True),
                "empresa": empresa.get_text(strip=True) if empresa else "Empresa no especificada",
                "ubicacion": ubic.get_text(strip=True) if ubic else "Ubicación no especificada",
                "link": f"https://www.computrabajo.com.{ubicacion}" + titulo["href"]
            })

        return trabajos

    except Exception as e:
        print(f"[Error Computrabajo] {e}")
        return []


def formatear_trabajos_telegram(trabajos):
    """
    Devuelve los resultados formateados para enviar en un mensaje de Telegram.
    """
    if not trabajos:
        return "❌ No se encontraron ofertas por ahora. Intenta con otro término."

    mensaje = "💼 *Ofertas recientes en Computrabajo:*\n\n"
    for t in trabajos:
        mensaje += f"• *{t['titulo']}*\n"
        mensaje += f"  🏢 {t['empresa']}\n"
        mensaje += f"  📍 {t['ubicacion']}\n"
        mensaje += f"  🔗 [Ver oferta]({t['link']})\n\n"
    return mensaje.strip()
