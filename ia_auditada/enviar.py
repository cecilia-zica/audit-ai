"""Classify the documents in batch and hand the result ta Dona Norma.

Dona Norma receives only what the input contract defines: it never learns which model
produced the prediction, nor the document's true type.

Week 49 carries a scanner defect: 30% of the pages arrive blurred and rotated, which
is what makes the accuracy really fall and gives Dona Norma something to detect.
"""

import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

import requests
from PIL import Image, ImageFilter

from ia_auditada.pontos_de_corte import PONTO_PADRAO
from ia_auditada.servico import VERSAO_LEITOR, VERSAO_MOTOR, classificar_imagem

MANIFESTO = Path("data/manifesto.json")
DONA_NORMA = "http://localhost:8000"

# O ponto de operacao vigente, declarado uma vez em pontos_de_corte.
LIMIAR = PONTO_PADRAO.rotulo()


def braco(confianca: float) -> str:
    """Return the arm this confidence falls into."""
    return PONTO_PADRAO.braco(confianca)


# Scanner com defeito: fora de foco, alimentador torto e resolucao baixa.
# Calibrado medindo o acerto do modelo: este nivel derruba de 91% para 78%,
# enquanto desfoque leve nao muda nada e desfoque forte demais parece fabricado.
DESFOQUE = 6.0
GIRO_GRAUS = 15.0
ESCALA = 0.35


def com_defeito(imagem: Image.Image) -> Image.Image:
    """Return the page as a faulty scanner would have produced it."""
    girada = imagem.rotate(random.uniform(-GIRO_GRAUS, GIRO_GRAUS), expand=True, fillcolor=255)
    largura, altura = girada.size
    reduzida = girada.resize((int(largura * ESCALA), int(altura * ESCALA)))
    perdida = reduzida.resize((largura, altura))
    return perdida.filter(ImageFilter.GaussianBlur(radius=DESFOQUE))


def montar(semanas: list[int], fracao_defeito: float, semente: int) -> list[dict]:
    """Classify every document and build the contract payload, week by week."""
    sorteio = random.Random(semente)
    manifesto = json.loads(MANIFESTO.read_text())
    sorteio.shuffle(manifesto)

    por_semana = len(manifesto) // len(semanas)
    base = datetime(2026, 11, 23)
    predicoes: list[dict] = []

    for indice, semana in enumerate(semanas):
        fatia = manifesto[indice * por_semana : (indice + 1) * por_semana]
        defeituosa = indice == len(semanas) - 1 and fracao_defeito > 0
        quantos_com_defeito = int(len(fatia) * fracao_defeito) if defeituosa else 0
        marcados = set(sorteio.sample(range(len(fatia)), quantos_com_defeito))

        for i, item in enumerate(fatia):
            imagem = Image.open(item["arquivo"])
            if i in marcados:
                imagem = com_defeito(imagem)
            saida = classificar_imagem(imagem)
            confianca = float(saida["confianca"])

            predicoes.append(
                {
                    "doc_id": item["doc_id"],
                    "link": f"/documentos/{item['doc_id']}",
                    "versao_leitor": VERSAO_LEITOR,
                    "versao_motor": VERSAO_MOTOR,
                    "previsto_em": (base + timedelta(weeks=indice, minutes=i)).isoformat(),
                    "tipo_saida": "rotulo",
                    "saida": saida["tipo"],
                    "decisao": braco(confianca),
                    "confianca": confianca,
                    "previsao_sombra": saida["tipo"],
                    "limiar_vigente": LIMIAR,
                    "semana": semana,
                }
            )
            if (i + 1) % 50 == 0:
                print(f"semana {semana}: {i + 1}/{len(fatia)} classificados")

        print(f"semana {semana}: {len(fatia)} documentos, {quantos_com_defeito} com defeito")

    return predicoes


def main() -> None:
    """Classify in batch and POST the predictions ta Dona Norma."""
    p = argparse.ArgumentParser(description="Classifica em lote e entrega aa Dona Norma.")
    p.add_argument("--semanas", nargs="+", type=int, required=True)
    p.add_argument("--defeito-final", type=float, default=0.30)
    p.add_argument("--semente", type=int, default=20261214)
    p.add_argument("--saida", default="data/predicoes.json")
    args = p.parse_args()

    predicoes = montar(args.semanas, args.defeito_final, args.semente)
    Path(args.saida).write_text(json.dumps(predicoes, indent=2))
    print(f"\n{len(predicoes)} predicoes em {args.saida}")

    resposta = requests.post(f"{DONA_NORMA}/predicoes", json={"predicoes": predicoes}, timeout=300)
    resposta.raise_for_status()
    print("POST /predicoes:", resposta.json())


if __name__ == "__main__":
    main()
