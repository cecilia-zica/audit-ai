#!/usr/bin/env bash
# Um comando para levantar a Dona Norma inteira, na ordem certa.
#
# A transformacao roda ANTES da API porque o painel le os marts que o dbt constroi.
# Esquecer esse passo e o jeito mais facil de ver numero velho na tela sem perceber,
# entao ele nao e opcional: faz parte de subir a aplicacao.
#
# Uso:  make subir       (ou ./scripts/subir.sh)
set -euo pipefail

cd "$(dirname "$0")/.."
RAIZ="$PWD"

export DATABASE_URL="${DATABASE_URL:-sqlite:///$RAIZ/demo.db}"
export DOCUMENTOS_DIR="${DOCUMENTOS_DIR:-$RAIZ/data/docs}"

passo() { printf '\n\033[1;35m▸ %s\033[0m\n' "$1"; }

passo "1/4  esquema do banco"
uv run python -c "from norma.adaptadores import db; db.criar_esquema()"

passo "2/4  ingestao: congela as semanas do banco da IA"
if [ -f data/ia.db ]; then
  uv run python -m norma.jobs.ingerir --origem data/ia.db --semana 48 --semana 49
else
  echo "  data/ia.db nao existe ainda — rode 'make dados' uma vez"
fi

passo "3/4  dbt: constroi os marts que o painel le"
(cd transformacao && "$RAIZ/.venv/bin/dbt" build --profiles-dir . --quiet)
echo "  marts prontos"

passo "4/4  API em http://localhost:8000  ·  /docs para o contrato"
exec uv run uvicorn norma.api:app --port 8000
