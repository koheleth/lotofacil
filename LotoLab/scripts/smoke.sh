#!/usr/bin/env bash
# Smoke test end-to-end: importação -> teoria -> backtest pequeno -> relatório -> interface (render).
set -euo pipefail
cd "$(dirname "$0")/.."
P=.venv/bin/python
$P -m lotolab import > /dev/null
$P -m lotolab theory --tickets 0 2 > /dev/null
$P -m lotolab backtest --start 3800 --end 3843 --config configs/quick.yaml > /dev/null
$P -m lotolab report | head -5
$P -m pytest -q tests/integration/test_ui.py
echo "SMOKE OK"
