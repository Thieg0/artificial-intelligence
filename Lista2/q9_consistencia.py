from q9_ontologia_livros import *
with onto:
    erro=Livro("LivroErrado"); erro.is_a.append(Ficcao); erro.is_a.append(NaoFiccao)   # viola AllDisjoint(Ficcao, NaoFiccao)
    try:
        sync_reasoner_hermit(infer_property_values=True, debug=0); print('consistente')
    except OwlReadyInconsistentOntologyError: print('INCONSISTENTE: LivroErrado e Ficcao e NaoFiccao ao mesmo tempo (classes disjuntas)')
    destroy_entity(erro)
    sync_reasoner_hermit(infer_property_values=True, debug=0); print('apos remover o individuo: consistente')
