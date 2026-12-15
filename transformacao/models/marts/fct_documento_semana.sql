-- Grain: one document per week, at the decision in force. One row per pair
-- (documento_id, semana) - the singular test in tests/ proves it.
select
    documento_id,
    semana,
    ciclo,
    tipo,
    braco,
    confianca,
    versao_leitor,
    versao_motor,
    limiar_vigente,
    orientacao,
    analisado_em,
    decidido_em,
    ingestao_id

from {{ ref('int_decisao_vigente') }}
