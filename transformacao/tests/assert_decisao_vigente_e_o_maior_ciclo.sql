-- The decision in force has to be the latest cycle read for that document in
-- that week. Returns rows when a newer cycle exists in the history and was
-- left out of the fact.
with maior_ciclo as (

    select
        documento_id,
        semana,
        max(ciclo) as ciclo
    from {{ ref('stg_ia__decisao') }}
    group by documento_id, semana

)

select
    f.documento_id,
    f.semana,
    f.ciclo     as ciclo_no_fato,
    m.ciclo     as ciclo_mais_recente
from {{ ref('fct_documento_semana') }} as f
join maior_ciclo as m
    on f.documento_id = m.documento_id
   and f.semana = m.semana
where f.ciclo <> m.ciclo
