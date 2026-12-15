# Dona Norma

Produto que audita a qualidade de uma IA de documentos de terceiros. A IA nao e o projeto.

- Alvo: demo ao vivo na quinta 17/12/2026. `docs/plano-3-dias.md` manda no que construir ate
  la; `docs/plano-do-projeto.md` e o produto completo; `docs/desenho-do-codigo.md` e a
  arquitetura final, para onde o codigo caminha.
- Python 3.12, uv (nunca pip), FastAPI, SQLAlchemy 2 sobre SQLite, React. Sem Docker na
  demo: o codigo le so DATABASE_URL, entao virar Postgres e trocar uma variavel.
- Camadas: api -> aplicacao -> adaptadores -> dominio. O dominio nao importa framework nem I/O.
- Quem le e escreve banco mora em `adaptadores/`: `db.py` (conexao), `tabelas.py` (ORM),
  `documentos.py` (os marts do dbt), `espelho.py` (o banco da IA), `configuracao.py` (a
  politica). Nenhum SQL acima dessa camada.
- Os tipos do dominio moram por assunto: `plano.py` (desenho e sorteio), `medidas.py`
  (unidade, estimativa, intervalo, cobertura), `revisao.py` (fila cega e revelacao).
- Cada formula existe uma vez em `dominio/estatistica.py`. A camada aplicacao nao pode
  importar numpy, scipy nem statsmodels, e o import-linter quebra o build se alguem violar.
- Estrato = tipo previsto x braco da decisao. Precisao e incondicional; escape, descoberta
  falsa e recusa indevida sao condicionais e nunca se chamam precisao.
- Regra de ouro da demo: todo numero na tela sai de codigo real rodando sobre documentos
  reais. O que nao foi construido vira slide de proximo passo, nunca tela falsa.
- O tipo verdadeiro do documento vive em `data/manifesto.json` e nunca entra no banco do
  Dona Norma. Quem o le e o `scripts/checar_demo.py` e o botao de completar revisoes.
- Nomes de modulos e entidades em portugues; docstrings e comentarios em ingles.
- Rodar: `make dados` uma vez, depois `make ingerir`, `make api` e `make ia` (`make ia-gemini` sobe a segunda IA na 8002); o painel sai de
  `cd frontend && npm run dev`. Testes: `make test`.
