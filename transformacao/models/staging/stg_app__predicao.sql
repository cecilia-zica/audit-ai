-- Grain: one prediction per document per week, as the app stored it for sampling.
with fonte as (

    select * from {{ source('app', 'predicao') }}

)

select
    cast(id as integer)              as predicao_id,
    cast(doc_id as varchar)          as documento_id,
    cast(semana as integer)          as semana,
    cast(link as varchar)            as link,
    cast(versao_leitor as varchar)   as versao_leitor,
    cast(versao_motor as varchar)    as versao_motor,
    cast(previsto_em as varchar)     as previsto_em,
    cast(tipo_saida as varchar)      as tipo_saida,
    cast(saida as varchar)           as tipo,
    cast(decisao as varchar)         as braco,
    cast(confianca as double)        as confianca,
    cast(previsao_sombra as varchar) as previsao_sombra,
    cast(limiar_vigente as varchar)  as limiar_vigente

from fonte
