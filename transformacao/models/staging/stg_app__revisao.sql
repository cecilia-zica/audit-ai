-- Grain: one human answer about one sampled unit. A correction points at the
-- review it replaces through corrige_revisao_id.
with fonte as (

    select * from {{ source('app', 'revisao') }}

)

select
    cast(id as integer)                 as revisao_id,
    cast(amostra_id as integer)         as amostra_id,
    cast(resposta as varchar)           as resposta,
    cast(origem as varchar)             as origem,
    cast(autor as varchar)              as autor,
    cast(revisado_em as varchar)        as revisado_em,
    cast(corrige_revisao_id as integer) as corrige_revisao_id

from fonte
