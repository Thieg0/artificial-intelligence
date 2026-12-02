"""Sistema de recomendacao de livros baseado em ontologia OWL 2 (Owlready2 + HermiT)."""
from owlready2 import *
import os
onto = get_ontology("http://example.org/livros.owl")
with onto:
    # ---------- Classes e hierarquia ----------
    class Livro(Thing): pass
    class Ficcao(Livro): pass
    class NaoFiccao(Livro): pass
    class FiccaoCientifica(Ficcao): pass
    class Fantasia(Ficcao): pass
    class Romance(Ficcao): pass
    class Tecnico(NaoFiccao): pass
    class Biografia(NaoFiccao): pass
    class Autor(Thing): pass
    class Leitor(Thing): pass
    class Genero(Thing): pass
    class Editora(Thing): pass
    class Idioma(Thing): pass
    class NivelLeitura(Thing): pass
    AllDisjoint([Ficcao, NaoFiccao])
    AllDisjoint([Livro, Autor, Leitor, Genero, Editora, Idioma, NivelLeitura])
    # ---------- Propriedades de objeto ----------
    class escritoPor(ObjectProperty): domain=[Livro]; range=[Autor]
    class escreveu(ObjectProperty): inverse_property=escritoPor
    class temGenero(ObjectProperty): domain=[Livro]; range=[Genero]
    class publicadoPor(ObjectProperty, FunctionalProperty): domain=[Livro]; range=[Editora]
    class escritoEm(ObjectProperty, FunctionalProperty): domain=[Livro]; range=[Idioma]
    class temNivel(ObjectProperty, FunctionalProperty): domain=[Livro]; range=[NivelLeitura]
    class prefereGenero(ObjectProperty): domain=[Leitor]; range=[Genero]
    class ePreferidoPor(ObjectProperty): inverse_property=prefereGenero
    class prefereAutor(ObjectProperty): domain=[Leitor]; range=[Autor]
    class autorPreferidoPor(ObjectProperty): inverse_property=prefereAutor
    class leu(ObjectProperty): domain=[Leitor]; range=[Livro]
    class leEm(ObjectProperty): domain=[Leitor]; range=[Idioma]
    class temNivelLeitura(ObjectProperty, FunctionalProperty): domain=[Leitor]; range=[NivelLeitura]
    class precedeNaSerie(ObjectProperty, TransitiveProperty): domain=[Livro]; range=[Livro]
    class similarA(ObjectProperty, SymmetricProperty): domain=[Livro]; range=[Livro]
    class adequadoPara(ObjectProperty): domain=[Livro]; range=[Leitor]
    # recomendacao implicita: cadeias de propriedades
    adequadoPara.property_chain.append(PropertyChain([temGenero, ePreferidoPor]))
    adequadoPara.property_chain.append(PropertyChain([escritoPor, autorPreferidoPor]))
    # ---------- Propriedades de dado ----------
    class titulo(DataProperty, FunctionalProperty): domain=[Livro]; range=[str]
    class numPaginas(DataProperty, FunctionalProperty): domain=[Livro]; range=[int]
    class anoPublicacao(DataProperty, FunctionalProperty): domain=[Livro]; range=[int]
    class notaMedia(DataProperty, FunctionalProperty): domain=[Livro]; range=[float]
    class nomeLeitor(DataProperty, FunctionalProperty): domain=[Leitor]; range=[str]
    class idade(DataProperty, FunctionalProperty): domain=[Leitor]; range=[int]
    # ---------- Classes definidas (classificacao automatica) ----------
    class LivroCurto(Livro):
        equivalent_to=[Livro & numPaginas.some(ConstrainedDatatype(int, max_inclusive=260))]
    class LivroLongo(Livro):
        equivalent_to=[Livro & numPaginas.some(ConstrainedDatatype(int, min_inclusive=600))]
    class BemAvaliado(Livro):
        equivalent_to=[Livro & notaMedia.some(ConstrainedDatatype(float, min_inclusive=4.3))]
    class LivroDeIA(Livro): pass
    class Classico(Livro):
        equivalent_to=[Livro & anoPublicacao.some(ConstrainedDatatype(int, max_inclusive=1970))]
    class LeitorIniciante(Leitor):
        equivalent_to=[Leitor & temNivelLeitura.value(None)]  # substituida abaixo
# classe definida baseada em individuo precisa existir antes
with onto:
    ini=NivelLeitura("Iniciante"); inter=NivelLeitura("Intermediario"); avan=NivelLeitura("Avancado")
    LeitorIniciante.equivalent_to=[Leitor & temNivelLeitura.value(ini)]
    class LivroAcessivel(Livro):
        equivalent_to=[Livro & temNivel.value(ini)]
    # ---------- Indivíduos ----------
    pt=Idioma("Portugues"); en=Idioma("Ingles")
    g_fc=Genero("GeneroFiccaoCientifica"); g_fa=Genero("GeneroFantasia"); g_ro=Genero("GeneroRomance"); g_te=Genero("GeneroTecnologia"); g_bio=Genero("GeneroBiografia")
    ed1=Editora("Aleph"); ed2=Editora("Pearson"); ed3=Editora("Companhia")
    asimov=Autor("Asimov"); herbert=Autor("Herbert"); tolkien=Autor("Tolkien"); martin=Autor("RobertMartin"); machado=Autor("MachadoDeAssis"); isaacson=Autor("Isaacson"); russell=Autor("RussellNorvig"); orwell=Autor("Orwell")
    def L(nome,cls,tit,pag,ano,nota,aut,gen,ed,idi,niv):
        l=cls(nome); l.titulo=tit; l.numPaginas=pag; l.anoPublicacao=ano; l.notaMedia=nota
        l.escritoPor=[aut]; l.temGenero=[gen]; l.publicadoPor=ed; l.escritoEm=idi; l.temNivel=niv; return l
    fund=L("Fundacao",FiccaoCientifica,"Fundação",255,1951,4.2,asimov,g_fc,ed1,pt,ini)
    robo=L("EuRobo",FiccaoCientifica,"Eu, Robô",253,1950,4.1,asimov,g_fc,ed1,pt,ini)
    duna=L("Duna",FiccaoCientifica,"Duna",680,1965,4.4,herbert,g_fc,ed1,pt,avan)
    hobbit=L("OHobbit",Fantasia,"O Hobbit",310,1937,4.3,tolkien,g_fa,ed3,pt,ini)
    n1984=L("Livro1984",FiccaoCientifica,"1984",330,1949,4.4,orwell,g_fc,ed3,pt,inter)
    dom=L("DomCasmurro",Romance,"Dom Casmurro",256,1899,4.0,machado,g_ro,ed3,pt,inter)
    clean=L("CleanCode",Tecnico,"Clean Code",464,2008,4.4,martin,g_te,ed2,en,inter)
    ia=L("AIMA",Tecnico,"Artificial Intelligence: A Modern Approach",1152,2020,4.5,russell,g_te,ed2,en,avan)
    ia.is_a.append(LivroDeIA)
    jobs=L("SteveJobs",Biografia,"Steve Jobs",656,2011,4.3,isaacson,g_bio,ed3,pt,inter)
    fund.precedeNaSerie=[robo]       # (ilustrativo) cadeia de serie para mostrar transitividade
    robo.precedeNaSerie=[duna]
    fund.similarA=[duna,n1984]
    # Leitores
    ana=Leitor("Ana"); ana.nomeLeitor="Ana"; ana.idade=19; ana.prefereGenero=[g_fc]; ana.leEm=[pt]; ana.temNivelLeitura=ini; ana.leu=[fund]
    bruno=Leitor("Bruno"); bruno.nomeLeitor="Bruno"; bruno.idade=34; bruno.prefereGenero=[g_te]; bruno.prefereAutor=[russell]; bruno.leEm=[en,pt]; bruno.temNivelLeitura=avan; bruno.leu=[clean]
    carla=Leitor("Carla"); carla.nomeLeitor="Carla"; carla.idade=45; carla.prefereGenero=[g_ro,g_bio]; carla.leEm=[pt]; carla.temNivelLeitura=inter; carla.leu=[]
    davi=Leitor("Davi"); davi.nomeLeitor="Davi"; davi.idade=16; davi.prefereGenero=[g_fa]; davi.leEm=[pt]; davi.temNivelLeitura=ini; davi.leu=[]
    ORDEM=ini,inter,avan
def recomendar(leitor, onto=onto, k=3):
    """Pontua os livros 'adequadoPara' (inferido) filtrando idioma, nivel e livros ja lidos. Retorna justificativas."""
    res=[]
    niv=ORDEM.index(leitor.temNivelLeitura)
    for l in onto.Livro.instances():
        if leitor not in l.adequadoPara: continue                     # inferido pelo reasoner
        if l in leitor.leu: continue
        if l.escritoEm not in leitor.leEm: continue
        if ORDEM.index(l.temNivel)>niv: continue
        just=[]
        if set(l.temGenero)&set(leitor.prefereGenero): just.append(f"genero preferido ({', '.join(g.name for g in l.temGenero)})")
        if set(l.escritoPor)&set(leitor.prefereAutor): just.append(f"autor preferido ({l.escritoPor[0].name})")
        sc=len(just)*10 + l.notaMedia + (1 if onto.BemAvaliado in l.is_a or l in onto.BemAvaliado.instances() else 0)
        res.append((round(sc,2),l.titulo,just,l.notaMedia))
    return sorted(res,key=lambda t:-t[0])[:k]
if __name__=='__main__':
    onto.save(file='livros.owl',format='rdfxml')
    print('classes',len(list(onto.classes())),'obj_props',len(list(onto.object_properties())),'data_props',len(list(onto.data_properties())),'individuos',len(list(onto.individuals())))
    print('ANTES do reasoner: LivroCurto =',[i.name for i in LivroCurto.instances()],'| Fundacao.adequadoPara =',[i.name for i in fund.adequadoPara])
    with onto: sync_reasoner_hermit(infer_property_values=True, debug=0)
    print('DEPOIS: LivroCurto =',sorted(i.name for i in LivroCurto.instances()))
    print('LivroLongo =',sorted(i.name for i in LivroLongo.instances()))
    print('BemAvaliado =',sorted(i.name for i in BemAvaliado.instances()))
    print('Classico =',sorted(i.name for i in Classico.instances()))
    print('LivroAcessivel =',sorted(i.name for i in LivroAcessivel.instances()))
    print('LeitorIniciante =',sorted(i.name for i in LeitorIniciante.instances()))
    print('precedeNaSerie(Fundacao) =',sorted(i.name for i in fund.precedeNaSerie),'(transitiva)')
    print('escreveu(Asimov) =',sorted(i.name for i in asimov.escreveu),'(inversa inferida)')
    print('similarA(Duna) =',sorted(i.name for i in duna.similarA),'(simetrica)')
    for l in (ana,bruno,carla,davi):
        print(l.name,'adequadoPara inferido:',sorted(x.name for x in onto.Livro.instances() if l in x.adequadoPara))
    for l in (ana,bruno,carla,davi):
        print('REC',l.name,recomendar(l))
