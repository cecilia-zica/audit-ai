-- Grain: one ISO week ingested, with what the ingestion job recorded about it.
with semana as (

    select distinct semana
    from {{ ref('stg_ia__decisao') }}

),

ingestao as (

    select
        cast(semana as integer)   as semana,
        cast(origem as varchar)   as origem,
        cast(ingerido_em as varchar) as ingerido_em,
        cast(n_linhas as integer) as n_linhas,
        cast(hash_lote as varchar) as hash_lote
    from {{ source('ia', 'ingestao') }}
    qualify row_number() over (partition by semana order by id desc) = 1

)

select
    s.semana,
    i.origem,
    i.ingerido_em,
    i.n_linhas,
    i.hash_lote
from semana as s
left join ingestao as i
    on s.semana = i.semana
