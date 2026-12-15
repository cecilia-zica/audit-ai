-- Grain: one predicted document type.
select distinct
    tipo as tipo
from {{ ref('stg_ia__decisao') }}
