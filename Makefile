.PHONY: instalar dados ingerir api ia semana checar restaurar test lint

instalar:   ## uma vez por maquina
	uv sync

dados:      ## uma vez so: puxa os documentos reais e classifica as semanas 48 e 49
	uv run python -m ia_auditada.baixar --tipos invoice form letter memo resume budget
	uv run python -m ia_auditada.enviar --semanas 48 49 --defeito-final 0.30
	uv run python -m ia_auditada.carregar --destino data/ia.db

ingerir:    ## a porta principal: le o banco da IA e congela a semana na Dona Norma
	uv run python -m norma.jobs.ingerir --origem data/ia.db --semana 48 --semana 49

subir:      ## UM COMANDO: esquema + ingestao + dbt + API, nessa ordem
	./scripts/subir.sh

transformar: ## so o dbt, quando o banco mudou e o painel precisa recalcular
	cd transformacao && ../.venv/bin/dbt build --profiles-dir .

api:        ## so a API, sem passar pelo dbt (use quando souber que os marts estao em dia)
	uv run uvicorn norma.api:app --port 8000

ia:         ## a IA auditada (DiT), em processo separado
	uv run uvicorn ia_auditada.servico:app --port 8001

ia-gemini:  ## a segunda IA auditada (Gemini), mesma forma de resposta, outra porta
	uv run uvicorn ia_gemini.servico:app --port 8002

semana:     ## sorteio + e-mail
	curl -fsX POST localhost:8000/jobs/semanal

checar:     ## so fale na demo os numeros que isto imprimir
	uv run python scripts/checar_demo.py

restaurar:  ## plano B em 5 segundos
	cp demo_backup.db demo.db

test:
	uv run pytest -q

lint:
	uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run lint-imports
