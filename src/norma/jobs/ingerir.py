"""Command line for the main door: read the AI's database and freeze a week."""

import argparse

from norma.adaptadores import db, espelho


def main() -> None:
    """Ingest one or more weeks from the audited AI's database."""
    p = argparse.ArgumentParser(description="Congela semanas do banco da IA na Dona Norma.")
    p.add_argument("--origem", default="data/ia.db")
    p.add_argument("--semana", type=int, action="append", required=True)
    args = p.parse_args()

    db.criar_esquema()
    for semana in args.semana:
        r = espelho.ingerir_semana(semana, args.origem)
        print(
            f"semana {r.semana}: {r.n_linhas} linhas · hash {r.hash_lote[:12]}… · {r.ingerido_em}"
        )


if __name__ == "__main__":
    main()
