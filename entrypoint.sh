#!/usr/bin/env bash
set -euo pipefail

SERVICE="${1:-${SERVICE_MODE:-bot}}"

echo "🚀 Entrypoint iniciado. Servicio: $SERVICE"
echo "   BOT_NAME=${BOT_NAME:-(no definido)}"
echo "   LLAMA_MODEL=${LLAMA_MODEL:-(no definido)}"

if [ -z "${GROQ_API_KEY:-}" ]; then
  echo "❌ ERROR: GROQ_API_KEY no está definida."
  exit 1
fi

case "$SERVICE" in
  bot)
    echo "🤖 Iniciando Farmabot..."
    exec python farmbot.py
    ;;
  admin)
    echo "💼 Iniciando panel admin (Streamlit)..."
    exec streamlit run admin_panel.py --server.port=8501 --server.address=0.0.0.0
    ;;
  test-groq)
    echo "🧠 Ejecutando test del modelo Llama..."
    exec python test_llama.py
    ;;
  *)
    echo "❓ Servicio desconocido: $SERVICE"
    exit 2
    ;;
esac
