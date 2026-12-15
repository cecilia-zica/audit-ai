-- Grain: one sampled document (one row of amostra), with its weight and the
-- human answer when there already is one. Stays empty until the app draws a
-- batch, which is the expected state before the first weekly draw.
with amostra as (

    select * from {{ ref('stg_app__amostra') }}

),

revisao_vigente as (

    select *
    from {{ ref('stg_app__revisao') }}
    qualify row_number() over (
        partition by amostra_id
        order by revisao_id desc
    ) = 1

),

decisao as (

    select
        documento_id,
        semana,
        tipo        as tipo_decisao,
        braco       as braco_decisao,
        confianca
    from {{ ref('fct_documento_semana') }}

)

select
    a.amostra_id,
    a.lote_id,
    a.documento_id,
    a.semana,
    a.tipo,
    a.braco,
    a.peso,
    a.fpc,
    a.n_populacao_estrato,
    a.n_amostra_estrato,
    a.ordem,
    d.confianca,
    r.revisao_id,
    r.resposta,
    r.origem        as origem_revisao,
    r.autor,
    r.revisado_em,
    case when r.revisao_id is not null then 1 else 0 end as foi_revisada

from amostra as a
left join decisao as d
    on a.documento_id = d.documento_id
   and a.semana = d.semana
left join revisao_vigente as r
    on a.amostra_id = r.amostra_id
