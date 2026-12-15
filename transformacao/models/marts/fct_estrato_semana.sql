-- Grain: one predicted type per week. Carries the population size N of every
-- stratum (type x branch), which is what the sampling weights divide by.
select
    tipo,
    semana,
    count(*)                                                as n_documentos,
    cast(sum(case when braco = 'aceito_auto'    then 1 else 0 end) as integer) as n_aceito_auto,
    cast(sum(case when braco = 'revisao_humana' then 1 else 0 end) as integer) as n_revisao_humana,
    cast(sum(case when braco = 'recusado_auto'  then 1 else 0 end) as integer) as n_recusado_auto,
    avg(confianca)                                          as confianca_media,
    min(confianca)                                          as confianca_minima,
    max(confianca)                                          as confianca_maxima

from {{ ref('fct_documento_semana') }}
group by tipo, semana
