"""Pull real scanned documents from the Hugging Face datasets API.

The images are public and come with their true label, which is what lets the demo
show the estimate from the sample next to the real accuracy over everything.
The true label is written to the manifest here and never reaches Dona Norma.
"""

import argparse
import json
import time
from pathlib import Path

import requests

DATASET = "jordyvl/rvl_cdip_100_examples_per_class"
ROTA = "https://datasets-server.huggingface.co/rows"
SPLITS = ("train", "test", "validation")
RAIZ = Path("data/docs")
MANIFESTO = Path("data/manifesto.json")


def _pagina(split: str, offset: int, length: int) -> dict:
    resposta = requests.get(
        ROTA,
        params={
            "dataset": DATASET,
            "config": "default",
            "split": split,
            "offset": offset,
            "length": length,
        },
        timeout=60,
    )
    resposta.raise_for_status()
    return resposta.json()


def baixar(tipos: list[str]) -> list[dict]:
    """Download every document of the requested types and return the manifest."""
    RAIZ.mkdir(parents=True, exist_ok=True)
    manifesto: list[dict] = []

    for split in SPLITS:
        cabeca = _pagina(split, 0, 1)
        nomes = cabeca["features"][1]["type"]["names"]
        total = cabeca["num_rows_total"]

        for offset in range(0, total, 100):
            dados = _pagina(split, offset, 100)
            for linha in dados["rows"]:
                rotulo = nomes[linha["row"]["label"]]
                if rotulo not in tipos:
                    continue
                doc_id = f"D{split[:2]}{linha['row_idx']:05d}"
                destino = RAIZ / f"{doc_id}.jpg"
                if not destino.exists():
                    imagem = requests.get(linha["row"]["image"]["src"], timeout=60)
                    imagem.raise_for_status()
                    destino.write_bytes(imagem.content)
                manifesto.append(
                    {"doc_id": doc_id, "arquivo": str(destino), "tipo_verdadeiro": rotulo}
                )
            print(f"{split} {offset + len(dados['rows'])}/{total} · {len(manifesto)} guardados")
            time.sleep(0.2)

    MANIFESTO.parent.mkdir(parents=True, exist_ok=True)
    MANIFESTO.write_text(json.dumps(manifesto, indent=2))
    return manifesto


def main() -> None:
    """Run the ingestion from the command line."""
    p = argparse.ArgumentParser(description="Puxa documentos reais da API do Hugging Face.")
    p.add_argument("--tipos", nargs="+", required=True)
    args = p.parse_args()

    manifesto = baixar(args.tipos)
    contagem: dict[str, int] = {}
    for item in manifesto:
        contagem[item["tipo_verdadeiro"]] = contagem.get(item["tipo_verdadeiro"], 0) + 1
    print(f"\n{len(manifesto)} documentos em {MANIFESTO}")
    for tipo, n in sorted(contagem.items()):
        print(f"  {tipo:10s} {n}")


if __name__ == "__main__":
    main()
