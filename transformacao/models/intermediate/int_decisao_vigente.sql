-- Grain: one document per week, kept at its most recent cycle.
-- This is the only place where "the decision in force" is decided; everything
-- downstream inherits the grain from here.
with decisao as (

    select * from {{ ref('stg_ia__decisao') }}

),

vigente as (

    select *
    from decisao
    qualify row_number() over (
        partition by documento_id, semana
        order by ciclo desc
    ) = 1

)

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

from vigente
