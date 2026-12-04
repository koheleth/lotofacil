#!/usr/bin/env bash
# Instalação local do LotoLab (Linux/macOS). Requer Python >= 3.11. Não usa rede depois de instalado.
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v uv >/dev/null 2>&1; then
  uv venv .venv
  uv pip install --python .venv/bin/python -r requirements.lock
  uv pip install --python .venv/bin/python --no-deps -e .
else
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.lock
  .venv/bin/pip install --no-deps -e .
fi
.venv/bin/python -m lotolab import
.venv/bin/python -m pytest -q -m "not slow"
echo "Pronto. Interface: .venv/bin/streamlit run src/lotolab/ui/app.py"
