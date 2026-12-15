-- Grain: one pair reader version x engine version seen in the decisions.
select distinct
    versao_leitor,
    versao_motor
from {{ ref('stg_ia__decisao') }}
