"""Load what the AI already classified into the AI's own database.

The 600 pages were classified once, in batch, and the result is in
`data/predicoes.json`. Running the model again would take two minutes and change
nothing, so this reads that file and writes it as the AI service would have.

Run `python -m ia_auditada.enviar` first if the file does not exist yet.
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

from ia_auditada import banco

PREDICOES = Path("data/predicoes.json")

# A devolutiva so existe no braco recusado: e o que o cliente recebe de volta.
ORIENTACAO = "Reenviar o documento: a leitura nao atingiu a confianca minima."


def para_linhas(predicoes: list[dict]) -> list[dict]:
    """Turn the batch output into one row per decision the AI took."""
    linhas = []
    for p in predicoes:
        recusado = p["decisao"] == "recusado_auto"
        linhas.append(
            {
                "documento_id": p["doc_id"],
                # Um reenvio geraria ciclo 2; o lote atual e sempre o primeiro.
                "ciclo": 1,
                "versao_leitor": p["versao_leitor"],
                "analisado_em": p["previsto_em"],
                "tipo_previsto": p["saida"],
                "confianca": p["confianca"],
                "semana": p["semana"],
                "versao_motor": p["versao_motor"],
                "veredito": p["decisao"],
                "limiar_vigente": p["limiar_vigente"],
                "decidido_em": p["previsto_em"],
                "orientacao": ORIENTACAO if recusado else None,
            }
        )
    return linhas


def main() -> None:
    """Load the batch result into the AI's database."""
    p = argparse.ArgumentParser(description="Carrega as predicoes no banco da IA.")
    p.add_argument("--origem", default=str(PREDICOES))
    p.add_argument("--destino", default=None, help="caminho do ia.db")
    args = p.parse_args()

    origem = Path(args.origem)
    if not origem.exists():
        raise SystemExit(
            f"{origem} nao existe. Rode primeiro:\n"
            "  uv run python -m ia_auditada.enviar --semanas 48 49 --defeito-final 0.30"
        )

    linhas = para_linhas(json.loads(origem.read_text()))
    gravadas = banco.gravar(linhas, args.destino)

    inicio = datetime.now().isoformat(timespec="seconds")
    print(f"{inicio} · {gravadas} decisoes gravadas em {args.destino or banco.CAMINHO}")
    if gravadas < len(linhas):
        print(f"  ({len(linhas) - gravadas} ja estavam la e foram ignoradas)")


if __name__ == "__main__":
    main()
