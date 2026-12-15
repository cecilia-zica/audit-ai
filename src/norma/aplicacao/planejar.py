"""Turns the audit policy into the week's sampling plan.

This is what the admin screen calls on every keystroke: change a rule, see what it
costs. Nothing is written — the plan stays a preview until the weekly job draws.

The allocation itself lives in `dominio.estatistica`. This module only decides the
total the policy asks for and dresses the result for the panel, so the formula that
splits a sample across types exists in exactly one place.
"""

from collections.abc import Mapping

from norma.dominio import estatistica
from norma.dominio.configuracao_auditoria import ConfiguracaoAuditoria
from norma.dominio.erros import EntradaInvalida
from norma.dominio.plano import LinhaDoPlano, PlanoDaSemana


def planejar(
    semana: int,
    populacao_por_tipo: Mapping[str, int],
    config: ConfiguracaoAuditoria,
    populacao_do_braco_com_piso: int = 0,
) -> PlanoDaSemana:
    """Build the sampling plan for one week under the policy in force.

    Args:
        semana: The week being planned.
        populacao_por_tipo: Auditable documents per predicted type, after the
            eligibility filter has removed what cannot change a decision.
        config: The audit policy.
        populacao_do_braco_com_piso: How many auditable documents sit in the arm
            the floor protects, so the total can be raised until the floor is met.

    Returns:
        How many documents each type contributes, and what it costs in hours.

    Raises:
        EntradaInvalida: If the week has no auditable documents.
    """
    n_populacao = sum(populacao_por_tipo.values())
    if n_populacao == 0:
        raise EntradaInvalida(f"a semana {semana} nao tem documentos auditaveis")

    regra = config.amostra
    # O piso protege um braco, e so faz sentido se aquele braco for auditavel. Com
    # ele fora da elegibilidade a contagem chegava aqui sem filtro nenhum, entao o
    # piso media contra uma populacao que o sorteio nunca poderia alcancar: ou se
    # dava por satisfeito sozinho, ou inflava o alvo atras de documentos que nao
    # entrariam. Fora da elegibilidade, nao ha braco para proteger.
    if regra.braco_do_piso not in config.elegibilidade.bracos:
        populacao_do_braco_com_piso = 0

    if regra.modo == "percentual":
        # A taxa define a FORMA — quanto cada tipo contribui. Teto e piso definem o
        # TAMANHO, e continuam valendo: sem isso uma taxa alta estouraria o teto e
        # uma taxa baixa deixaria o braco protegido descoberto.
        pedido = _por_taxa(populacao_por_tipo, config)
        alvo = estatistica.levantar_pelo_piso(
            min(sum(pedido.values()), regra.teto, n_populacao),
            n_populacao,
            populacao_do_braco_com_piso,
            regra.piso,
        )
        por_tipo = _reescalar(pedido, populacao_por_tipo, alvo)
    else:
        plano = estatistica.planejar_amostra(
            populacao_por_tipo,
            n_total=_total_pedido(n_populacao, config),
            margem=regra.margem_alvo,
            p=regra.p_esperado,
            nivel=regra.nivel,
            populacao_do_braco_com_piso=populacao_do_braco_com_piso,
            piso_do_braco=regra.piso,
            braco_com_piso=regra.braco_do_piso,
        )
        # Nos modos por margem e por joelho o total vem de uma conta, e o minimo
        # por tipo nao se aplica: forcar um piso por estrato furaria o teto que a
        # politica pediu. O minimo e uma garantia do modo percentual, onde a taxa
        # de um tipo pequeno pode arredondar para zero.
        por_tipo = {a.tipo: a.n_amostra for a in plano.alocacoes}

    linhas = [
        LinhaDoPlano(
            tipo=tipo,
            n_populacao=populacao_por_tipo[tipo],
            n_amostra=n_amostra,
            peso=populacao_por_tipo[tipo] / n_amostra if n_amostra else 0.0,
            fpc=estatistica.fpc(populacao_por_tipo[tipo], n_amostra),
            horas=config.horas(n_amostra),
        )
        for tipo, n_amostra in sorted(por_tipo.items())
    ]

    n_amostra_total = sum(linha.n_amostra for linha in linhas)
    return PlanoDaSemana(
        semana=semana,
        linhas=linhas,
        n_populacao=n_populacao,
        n_amostra=n_amostra_total,
        horas_censo=config.horas(n_populacao),
        horas_amostra=config.horas(n_amostra_total),
        economia=1 - n_amostra_total / n_populacao,
        braco_do_piso=regra.braco_do_piso,
    )


def _por_taxa(
    populacao_por_tipo: Mapping[str, int], config: ConfiguracaoAuditoria
) -> dict[str, int]:
    """Apply one rate per document type, the way an operation usually runs it.

    The rate belongs to the type, so it is applied to that type's population and
    never averaged across types: averaging would hand a type configured at zero the
    same share as one configured at a hundred percent.
    """
    regra = config.amostra
    return {
        tipo: min(
            max(round(n * regra.taxa_por_tipo.get(tipo, 0.10)), regra.minimo_por_tipo, 1),
            n,
        )
        for tipo, n in populacao_por_tipo.items()
    }


def _total_pedido(n_populacao: int, config: ConfiguracaoAuditoria) -> int | None:
    """Return the total the policy asks for, or None to let the closed form decide.

    The three modes approach the same number from different directions: a rate per
    type is how an operation usually runs it, the closed form solves for a target
    margin, and the knee stops where the next document stops buying precision.
    """
    regra = config.amostra
    if regra.modo == "margem":
        return None

    if regra.modo == "joelho":
        bruto = estatistica.curva_de_joelho(
            n_populacao,
            p=regra.p_esperado,
            nivel=regra.nivel,
            ganho_minimo=regra.ganho_minimo,
        ).joelho
    else:
        media = sum(regra.taxa_por_tipo.values()) / max(1, len(regra.taxa_por_tipo))
        bruto = round(n_populacao * media)

    return max(1, min(bruto, regra.teto, n_populacao))


def _reescalar(
    pedido: Mapping[str, int], populacao: Mapping[str, int], alvo: int
) -> dict[str, int]:
    """Scale a per-type ask up or down until it sums to ``alvo``.

    Keeps the shape the rates asked for while obeying the ceiling and the floor, and
    never takes a type below one unit or above the documents it actually has. The
    remainder is handed out largest-first, so the rounding error lands where it
    matters least in relative terms.

    Args:
        pedido: Units each type asked for.
        populacao: Units each type has.
        alvo: Total the plan must reach.

    Returns:
        The adjusted allocation, summing to ``alvo`` whenever the populations allow.
    """
    total = sum(pedido.values())
    if total == alvo or total == 0:
        return dict(pedido)

    fator = alvo / total
    ajustado = {tipo: min(max(int(n * fator), 1), populacao[tipo]) for tipo, n in pedido.items()}

    # Distribui o que faltou (ou devolve o que sobrou) do maior estrato para o menor.
    ordem = sorted(ajustado, key=lambda tipo: populacao[tipo], reverse=True)
    while sum(ajustado.values()) != alvo:
        sobra = sum(ajustado.values()) - alvo
        mexeu = False
        for tipo in ordem:
            if sobra > 0 and ajustado[tipo] > 1:
                ajustado[tipo] -= 1
                mexeu = True
            elif sobra < 0 and ajustado[tipo] < populacao[tipo]:
                ajustado[tipo] += 1
                mexeu = True
            if sum(ajustado.values()) == alvo:
                break
        if not mexeu:
            break

    return ajustado
