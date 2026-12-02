"""Q15: ontologia OWL 2 de pizzas com raciocinio (HermiT via Owlready2). Equivalente ao que se faz no Protege."""
from owlready2 import *
o=get_ontology("http://example.org/pizzaria.owl")
with o:
    class Alimento(Thing): pass
    class Pizza(Alimento): pass
    class Cobertura(Alimento): pass
    class Queijo(Cobertura): pass
    class Carne(Cobertura): pass
    class Vegetal(Cobertura): pass
    class Muçarela(Queijo): pass
    class Calabresa(Carne): pass
    class Presunto(Carne): pass
    class Tomate(Vegetal): pass
    class Cogumelo(Vegetal): pass
    class Manjericao(Vegetal): pass
    AllDisjoint([Queijo,Carne,Vegetal])
    AllDisjoint([Pizza,Cobertura])
    class temCobertura(ObjectProperty): domain=[Pizza]; range=[Cobertura]
    class eCoberturaDe(ObjectProperty): inverse_property=temCobertura
    class preco(DataProperty, FunctionalProperty): domain=[Pizza]; range=[float]
    class PizzaVegetariana(Pizza):
        equivalent_to=[Pizza & temCobertura.some(Cobertura) & temCobertura.only(Queijo|Vegetal)]
    class PizzaDeCarne(Pizza):
        equivalent_to=[Pizza & temCobertura.some(Carne)]
    class PizzaCara(Pizza):
        equivalent_to=[Pizza & preco.some(ConstrainedDatatype(float,min_inclusive=50.0))]
    class PizzaSimples(Pizza):
        equivalent_to=[Pizza & temCobertura.exactly(2,Cobertura)]
    class PizzaVegetarianaComCalabresa(PizzaVegetariana):
        equivalent_to=[PizzaVegetariana & temCobertura.some(Calabresa)]   # deve ser insatisfativel
    def mk(nome,cobs,p=None):
        x=Pizza(nome); x.temCobertura=cobs
        x.is_a.append(temCobertura.only(Or([type(c) for c in cobs])))   # axioma de fechamento
        if p: x.preco=p
        return x
    mu=Muçarela("m1"); tom=Tomate("t1"); man=Manjericao("mj1"); cal=Calabresa("c1"); pre=Presunto("p1"); cog=Cogumelo("g1")
    AllDifferent([mu,tom,man,cal,pre,cog])   # sem isso o reasoner nao conta coberturas
    margherita=mk("Margherita",[mu,tom,man],p=38.0)
    calabresa=mk("PizzaCalabresa",[mu,cal],p=45.0)
    quatro=mk("PizzaPresuntoCogumelo",[mu,pre,cog],p=52.0)
    marg_aberta=Pizza("PizzaSemFechamento"); marg_aberta.temCobertura=[mu,tom]   # sem 'only': mundo aberto
if __name__=='__main__':
    o.save(file='pizzaria.owl',format='rdfxml')
    with o: sync_reasoner_hermit(infer_property_values=True,debug=0)
    for c in (PizzaVegetariana,PizzaDeCarne,PizzaCara,PizzaSimples): print(c.name,'=',sorted(i.name for i in c.instances()))
    print('classes insatisfativeis:',[c.name for c in default_world.inconsistent_classes()])
    print('subclasses inferidas de PizzaVegetariana:',[c.name for c in PizzaVegetariana.descendants() if c is not PizzaVegetariana])
    print('mu.eCoberturaDe =',[i.name for i in mu.eCoberturaDe])
    print('pais inferidos de Margherita:',[c.name for c in margherita.is_a if hasattr(c,'name')])
