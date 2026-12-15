-- Grain: one sampled document inside one weekly batch.
with fonte as (

    select * from {{ source('app', 'amostra') }}

)

select
    cast(id as integer)                   as amostra_id,
    cast(lote_id as integer)              as lote_id,
    cast(documento_id as varchar)         as documento_id,
    cast(semana as integer)               as semana,
    cast(tipo as varchar)                 as tipo,
    cast(braco as varchar)                as braco,
    cast(peso as double)                  as peso,
    cast(fpc as double)                   as fpc,
    cast(n_populacao_estrato as integer)  as n_populacao_estrato,
    cast(n_amostra_estrato as integer)    as n_amostra_estrato,
    cast(ordem as integer)                as ordem,
    cast(fase as varchar)                 as fase

from fonte
