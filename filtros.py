"""Filtros do seu perfil e cálculo da dificuldade."""

import json
import re
import unicodedata
from datetime import date, datetime

from buscar import baixar

NIVEIS = {"fundamental": 1, "medio": 2, "tecnico": 3, "superior": 4}

AREAS = {
    "saude": "saude enferm medic farmac odonto dentista fisioterap psicolog nutricion biomedic",
    "educacao": "educacao professor pedagog docente monitor creche",
    "administrativa": "administrativ administrador escriturario secretari recepcion",
    "ti": "informatica tecnologia_da_informacao programador desenvolvedor analista_de_sistemas",
    "seguranca": "guarda policia policial bombeiro vigilante agente_penitenci",
    "juridica": "advogad procurador juridic direito defensor",
    "engenharia": "engenheir arquitet agrimensor",
    "contabil": "contador contabil fiscal auditor financeir tesour",
    "operacional": "motorista operador servicos_gerais pedreiro eletricista cozinh merendeir zelador",
    "social": "assistente_social servico_social cuidador",
}


# Quando a lista não diz os cargos ("Vários Cargos"), é preciso procurar no texto
# inteiro. Ali só vale nome de cargo: "Secretaria de Administração" ou "noções de
# informática" aparecem em concurso de qualquer área.
CARGOS_NO_TEXTO = {
    "administrativa": "assistente_administrativo auxiliar_administrativo agente_administrativo "
                      "tecnico_administrativo analista_administrativo oficial_administrativo "
                      "auxiliar_de_administracao assistente_de_administracao administrador "
                      "escriturario recepcionista secretario_escolar secretario_executivo",
    "ti": "tecnico_em_informatica tecnico_de_informatica analista_de_informatica "
          "analista_de_tecnologia tecnico_em_tecnologia_da_informacao analista_de_sistemas "
          "programador desenvolvedor",
}


# Nomes que aparecem para quem está configurando (a ordem é a numeração da lista).
NOMES_AREAS = {
    "saude": "Saúde (enfermagem, farmácia, odontologia...)",
    "educacao": "Educação (professor, monitor, creche...)",
    "administrativa": "Administrativa (assistente, escriturário, secretaria...)",
    "ti": "Tecnologia da Informação (informática, programação...)",
    "seguranca": "Segurança (guarda, polícia, bombeiro...)",
    "juridica": "Jurídica (advogado, procurador...)",
    "engenharia": "Engenharia e arquitetura",
    "contabil": "Contábil e fiscal (contador, auditor, fiscal...)",
    "operacional": "Operacional (motorista, serviços gerais, cozinha...)",
    "social": "Assistência social (assistente social, cuidador...)",
}


def simples(texto):
    """Tira acentos e deixa minúsculo."""
    texto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in texto if unicodedata.category(c) != "Mn").lower()


def cidades_da_regiao(cidade, uf):
    """Pergunta ao IBGE quais cidades ficam na mesma região imediata que a sua."""
    url = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/%s/municipios" % uf
    municipios = json.loads(baixar(url))

    def regiao(m):
        return (m.get("regiao-imediata") or {}).get("id")

    minha = next((m for m in municipios if simples(m["nome"]) == simples(cidade)), None)
    if not minha:
        raise ValueError("Cidade '%s' não encontrada no estado %s. Confira a escrita." % (cidade, uf))
    if not regiao(minha):
        return [minha["nome"]]
    return [m["nome"] for m in municipios if regiao(m) == regiao(minha)]


def _tem_nome(texto, nome):
    return re.search(r"(?<!\w)%s(?!\w)" % re.escape(simples(nome)), texto) is not None


def atende_local(c, cidades, uf):
    """Só passa se houver vaga na sua cidade ou região."""
    if c["uf"] and c["uf"] != uf and not c["nacional"]:
        return False
    # Prefeitura ou câmara: vale a cidade do próprio órgão.
    municipal = re.match(r"(?:prefeitura|camara)(?: municipal)? de (.+?)(?:\s*[-(]\s*([a-z]{2})\b|$| abre)",
                         simples(c["orgao"]))
    if municipal:
        estado = (municipal.group(2) or c["uf"]).upper()
        return estado == uf and municipal.group(1).strip() in [simples(n) for n in cidades]
    texto = simples(c["titulo"] + " " + c["texto"])
    # "Estado de São Paulo" não conta como a cidade de São Paulo.
    texto = re.sub(r"(estado|governo) d[eo] [\w ]{3,20}", " ", texto)
    # No JC não há campo de estado: exige a sigla no texto.
    if c["fonte"] == "JC Concursos" and not re.search(r"(?<!\w)%s(?!\w)" % uf.lower(), texto):
        return False
    return any(_tem_nome(texto, n) for n in cidades)


def atende_escolaridade(c, minha):
    texto = simples(c["escolaridade"])
    pedidos = [nivel for nome, nivel in NIVEIS.items() if nome in texto]
    return not pedidos or min(pedidos) <= NIVEIS[minha]


def atende_area(c, areas):
    """Passa se o concurso tiver cargo de pelo menos uma das áreas marcadas."""
    if isinstance(areas, str):
        areas = [areas]
    areas = [simples(a).strip() for a in areas]
    if not areas or "qualquer" in areas:
        return True

    def achou(lista, texto):
        palavras = [p for a in areas for p in lista.get(a, AREAS.get(a, a.replace(" ", "_"))).split()]
        return any(re.search(r"(?<!\w)" + re.escape(p.replace("_", " ")), texto) for p in palavras)

    cargos = simples(c["cargos"])
    if achou({}, cargos):
        return True
    # Se a lista já diz os cargos, vale ela; senão procura no texto completo.
    if cargos and "varios" not in cargos and "diversos" not in cargos:
        return False
    return achou(CARGOS_NO_TEXTO, simples(c["titulo"] + " " + c["texto"]))


def atende_idade(c, idade):
    texto = simples(c["texto"])
    if idade < 18 and not re.search(r"aprendiz|estagi|1[4-7] anos", texto):
        return False
    padroes = [
        r"idade maxima (?:de |: ?)?(\d{2})",
        r"(?:ter|possuir|com) (?:no|ate o) maximo (\d{2}) anos",
        r"(?:idade entre|ter entre) \d{2} e (\d{2}) anos",
    ]
    limites = [int(n) for p in padroes for n in re.findall(p, texto)]
    return not limites or idade <= max(limites)


def no_prazo(c, hoje=None):
    if not c["prazo"]:
        return True
    return datetime.strptime(c["prazo"], "%d/%m/%Y").date() >= (hoje or date.today())


def valor_salario(texto):
    achado = re.search(r"[\d.]+(?:,\d{1,2})?", texto.replace("R$", ""))
    if not achado or not achado.group(0).strip("."):
        return 0.0
    valor = float(achado.group(0).replace(".", "").replace(",", "."))
    return valor * 1000 if "mil" in texto else valor


def atende_salario(c, minimo):
    """Esconde salário abaixo do mínimo. Sem salário informado, o concurso continua."""
    salario = valor_salario(c["salario"])
    return not minimo or not salario or salario >= minimo


def dificuldade(c):
    """Estimativa por pontos: quanto mais pontos, mais difícil."""
    pontos = 0
    salario = valor_salario(c["salario"])
    pontos += 2 if salario >= 8000 else 1 if salario >= 4000 else 0
    if "superior" in simples(c["escolaridade"]):
        pontos += 1
    if c["vagas"] is not None and c["vagas"] <= 5:
        pontos += 1
    if simples(c.get("banca", "")) in ("cebraspe", "fgv", "fcc", "cesgranrio"):
        pontos += 2
    if c["nacional"]:
        pontos += 1
    return "Difícil" if pontos >= 4 else "Médio" if pontos >= 2 else "Fácil"
