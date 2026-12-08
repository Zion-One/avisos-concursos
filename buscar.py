"""Busca concursos nas fontes. Usa só a biblioteca padrão do Python."""

import html
import re
import time
import urllib.request
import xml.etree.ElementTree as ET

PCI = "https://www.pciconcursos.com.br/concursos/"
JC_FEED = "https://jcconcursos.com.br/feed"

REGIOES = {
    "sudeste": "ES MG RJ SP",
    "sul": "PR RS SC",
    "nordeste": "AL BA CE MA PB PE PI RN SE",
    "norte": "AC AM AP PA RO RR TO",
    "centrooeste": "DF GO MS MT",
}


def baixar(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (AvisoConcursos)"})
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        dados = resposta.read()
        codificacao = resposta.headers.get_content_charset() or "utf-8"
    return dados.decode(codificacao, errors="replace")


def limpar(trecho):
    """Remove as marcas HTML e deixa só o texto."""
    texto = re.sub(r"(?is)<(script|style).*?</\1>", " ", trecho)
    texto = re.sub(r"<[^>]+>", " ", texto)
    return re.sub(r"\s+", " ", html.unescape(texto)).strip()


def _campo(bloco, classe):
    achado = re.search(r'<div class="%s">(.*?)</div>' % classe, bloco, re.S)
    return achado.group(1) if achado else ""


def ler_lista_pci(pagina, nacional):
    concursos = []
    for bloco in re.split(r'<div class="[a-z]a" onclick', pagina)[1:]:
        url = re.search(r'data-url="([^"]+)"', bloco)
        orgao = re.search(r'<div class="ca">\s*<a [^>]*title="([^"]*)"[^>]*>(.*?)</a>', bloco, re.S)
        if not url or not orgao:
            continue
        detalhes = _campo(bloco, "cd")
        partes = [limpar(p) for p in re.split(r"<br\s*/?>|<span>", detalhes)]
        partes = [p for p in partes if p]
        datas = re.findall(r"\d{2}/\d{2}/\d{4}", bloco.split('class="ce"')[-1])
        salario = re.search(r"R\$\s*[\d.]+(?:,\d{2})?", partes[0] if partes else "")
        vagas = re.search(r"([\d.]+)\s+vagas?", partes[0] if partes else "")
        concursos.append({
            "fonte": "PCI Concursos",
            "url": url.group(1),
            "orgao": limpar(orgao.group(2)),
            "titulo": html.unescape(orgao.group(1)),
            "uf": limpar(_campo(bloco, "cc")),
            "nacional": nacional,
            "vagas": int(vagas.group(1).replace(".", "")) if vagas else None,
            "salario": salario.group(0) if salario else "",
            "cargos": partes[1] if len(partes) > 1 else "",
            "escolaridade": partes[2] if len(partes) > 2 else "",
            "prazo": datas[-1] if datas else "",
            "texto": "",
        })
    return concursos


def buscar_pci(uf):
    regiao = next((r for r, ufs in REGIOES.items() if uf in ufs.split()), None)
    if not regiao:
        raise ValueError("Estado desconhecido: " + uf)
    do_estado = [c for c in ler_lista_pci(baixar(PCI + regiao + "/"), False) if c["uf"] == uf]
    nacionais = ler_lista_pci(baixar(PCI + "nacional/"), True)
    if not do_estado and not nacionais:
        raise RuntimeError("Nenhum concurso lido: o site pode ter mudado de formato.")
    return do_estado + nacionais


def detalhar(concurso):
    """Abre a página do concurso e guarda o texto completo (só para o PCI)."""
    if concurso["fonte"] != "PCI Concursos":
        return
    time.sleep(1)  # educação com o site: um pedido por segundo
    pagina = baixar(concurso["url"])
    corpo = re.search(r'itemprop="articleBody">(.*?)</article>', pagina, re.S)
    if not corpo:
        raise RuntimeError("Página sem texto: " + concurso["url"])
    concurso["texto"] = limpar(corpo.group(1))
    banca = re.search(
        r"\b(Cebraspe|FGV|FCC|Vunesp|Cesgranrio|IBFC|IDECAN|AOCP|Fundatec|Consulplan|"
        r"Quadrix|CETAP|FADESP|FUNDEP|Instituto Mais|Avança SP|FEPESE|IDIB|Access)\b",
        concurso["texto"], re.I)
    concurso["banca"] = banca.group(1) if banca else ""


def buscar_jc():
    """Segunda fonte: notícias recentes do JC Concursos (RSS público)."""
    raiz = ET.fromstring(baixar(JC_FEED).encode("utf-8"))
    concursos = []
    for item in raiz.iter("item"):
        titulo = limpar(item.findtext("title", ""))
        resumo = limpar(item.findtext("description", ""))
        link = item.findtext("link", "").strip()
        tudo = titulo + " " + resumo
        if not re.search(r"concurso|processo seletivo", tudo, re.I):
            continue
        if not re.search(r"\babre\b|abert|inscriç", tudo, re.I):
            continue
        salario = re.search(r"R\$\s*[\d.]+(?:,\d{1,2})?(?:\s*mil\b)?", tudo)
        vagas = re.search(r"([\d.]+)\s+vagas", tudo)
        concursos.append({
            "fonte": "JC Concursos",
            "url": link,
            "orgao": titulo,
            "titulo": titulo,
            "uf": "",
            "nacional": False,
            "vagas": int(vagas.group(1).replace(".", "")) if vagas and vagas.group(1).strip(".") else None,
            "salario": salario.group(0) if salario else "",
            "cargos": "",
            "escolaridade": "",
            "prazo": "",
            "texto": resumo,
            "banca": "",
        })
    return concursos
