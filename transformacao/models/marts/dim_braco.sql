-- Grain: one decision branch. The three branches are the engine's whole output
-- space, so the list is declared here instead of being read from the data.
select * from (
    values
        ('aceito_auto',   'A IA aceitou sozinha, acima do limiar de aceite.'),
        ('revisao_humana','A IA ficou na faixa do meio e mandou para uma pessoa.'),
        ('recusado_auto', 'A IA recusou sozinha, abaixo do limiar de recusa.')
) as b(braco, descricao)
