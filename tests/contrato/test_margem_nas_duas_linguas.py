"""The planning margin exists twice, and this is what keeps the two honest.

`dominio/estatistica.py` owns every formula, but the margin curve redraws itself
while someone drags a slider, so the panel needs the same arithmetic in the browser
rather than one round trip per pixel. Two copies are allowed here; two copies that
drift apart are not, and a hardcoded 1.96 on the TypeScript side already happened
once.

This test runs both over the same grid and fails the build when they disagree.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from norma.dominio.estatistica import margem_para_tamanho

RAIZ = Path(__file__).resolve().parents[2]
PAINEL = RAIZ / "frontend"

# p, n, N, nivel — inclui os cinco niveis que a politica oferece, o censo (n == N),
# a amostra minima e um p fora de 0,9 para que o z nao seja a unica coisa variando.
GRADE = [
    (0.9, 95, 300, 0.95),
    (0.9, 1, 300, 0.95),
    (0.9, 300, 300, 0.95),
    (0.9, 138, 10_000, 0.95),
    (0.5, 60, 240, 0.95),
    (0.75, 60, 240, 0.8),
    (0.9, 60, 240, 0.9),
    (0.9, 60, 240, 0.98),
    (0.95, 60, 240, 0.99),
]

ROTEIRO = """
import { margemPlanejada } from "./src/dominio/estimativa";
const grade = JSON.parse(process.argv[2]);
console.log(JSON.stringify(grade.map(([p, n, N, nivel]) => margemPlanejada(p, n, N, nivel))));
"""


@pytest.mark.skipif(shutil.which("npx") is None, reason="sem node para rodar o painel")
def test_a_margem_do_painel_bate_com_a_do_dominio() -> None:
    roteiro = PAINEL / "_margem_contrato.ts"
    roteiro.write_text(ROTEIRO, encoding="utf-8")
    try:
        saida = subprocess.run(
            ["npx", "--yes", "tsx", roteiro.name, json.dumps(GRADE)],
            cwd=PAINEL,
            capture_output=True,
            text=True,
            timeout=180,
            check=True,
        )
    finally:
        roteiro.unlink(missing_ok=True)

    do_painel = json.loads(saida.stdout.strip().splitlines()[-1])
    do_dominio = [margem_para_tamanho(n, n_pop, p=p, nivel=nivel) for p, n, n_pop, nivel in GRADE]

    for (p, n, n_pop, nivel), painel, dominio in zip(GRADE, do_painel, do_dominio, strict=True):
        assert painel == pytest.approx(dominio, abs=5e-5), (
            f"p={p} n={n} N={n_pop} nivel={nivel}: painel {painel}, dominio {dominio}"
        )
