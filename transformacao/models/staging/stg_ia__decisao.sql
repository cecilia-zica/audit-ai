-- Grain: one decision about one document in one cycle. 1:1 with origem_decisao.
-- Renames and types only, no joins: the full history stays readable here.
with fonte as (

    select * from {{ source('ia', 'origem_decisao') }}

)

select
    cast(documento_id as varchar)          as documento_id,
    cast(ciclo as integer)                 as ciclo,
    cast(semana as integer)                as semana,
    cast(versao_leitor as varchar)         as versao_leitor,
    cast(versao_motor as varchar)          as versao_motor,
    cast(tipo_previsto as varchar)         as tipo,
    cast(veredito as varchar)              as braco,
    cast(confianca as double)              as confianca,
    cast(limiar_vigente as varchar)        as limiar_vigente,
    cast(orientacao as varchar)            as orientacao,
    cast(analisado_em as varchar)          as analisado_em,
    cast(decidido_em as varchar)           as decidido_em,
    cast(ingerido_em as varchar)           as ingerido_em,
    cast(ingestao_id as integer)           as ingestao_id,
    cast(hash_linha as varchar)            as hash_linha

from fonte
