-- The grain of the project, written out: one document, per week, once.
-- Returns rows only when a document shows up twice in the same week.
select
    documento_id,
    semana,
    count(*) as n_linhas
from {{ ref('fct_documento_semana') }}
group by documento_id, semana
having count(*) > 1
