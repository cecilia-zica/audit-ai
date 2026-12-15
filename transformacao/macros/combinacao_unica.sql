{#
    Generic test: fails when a combination of columns is not unique.

    Local stand-in for dbt_utils.unique_combination_of_columns, so the project
    builds with no package download.

    Args:
        model: the relation under test, injected by dbt.
        combinacao: the columns that together form the grain, comma separated.

    Returns:
        One row per duplicated combination; no rows means the grain holds.
#}
{% test combinacao_unica(model, combinacao) %}

select
    {{ combinacao }},
    count(*) as n_linhas
from {{ model }}
group by {{ combinacao }}
having count(*) > 1

{% endtest %}
