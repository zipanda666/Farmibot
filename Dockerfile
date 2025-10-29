# ---------------------------------------------------------
# Imagen base: Python ligera
# ---------------------------------------------------------
FROM python:3.11-slim

# ---------------------------------------------------------
# Variables de entorno básicas
# ---------------------------------------------------------
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VIRTUALENVS_CREATE=false

# ---------------------------------------------------------
# Instalar dependencias del sistema
# ---------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl git ca-certificates gettext \
 && rm -rf /var/lib/apt/lists/*

# ---------------------------------------------------------
# Crear usuario no-root y directorio de trabajo
# ---------------------------------------------------------
RUN useradd -m farmibot && mkdir -p /home/farmibot/app
WORKDIR /home/farmibot/app

# ---------------------------------------------------------
# Copiar requirements e instalar dependencias
# ---------------------------------------------------------
COPY requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# ---------------------------------------------------------
# Copiar entrypoint y darle permisos antes de cambiar de usuario
# (IMPORTANTE: hacerlo antes del USER para evitar errores de permisos en Windows)
# ---------------------------------------------------------
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 755 /usr/local/bin/entrypoint.sh

# ---------------------------------------------------------
# Copiar el resto del proyecto y ajustar permisos
# ---------------------------------------------------------
COPY . /home/farmibot/app
RUN chown -R farmibot:farmibot /home/farmibot/app

# ---------------------------------------------------------
# Cambiar al usuario no-root
# ---------------------------------------------------------
USER farmibot
ENV PATH="/home/farmibot/.local/bin:${PATH}"

# ---------------------------------------------------------
# Exponer el puerto del panel admin (Streamlit)
# ---------------------------------------------------------
EXPOSE 8501

# ---------------------------------------------------------
# Entrypoint y comando por defecto
# ---------------------------------------------------------
ENTRYPOINT ["bash", "/usr/local/bin/entrypoint.sh"]
CMD ["bot"]
