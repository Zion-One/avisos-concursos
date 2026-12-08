"""Programa principal: busca, filtra, monta o e-mail e envia."""

import hashlib
import html
import json
import os
import re
import smtplib
import sys
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

import buscar
import filtros

PASTA = Path(__file__).parent
MAXIMO_POR_EMAIL = 20
CORES = {  # cor do texto, cor do fundo, bolinha
    "Fácil": ("#2f6b45", "#e8f4ec", "🟢"),
    "Médio": ("#8a5a00", "#fdf1d6", "🟡"),
    "Difícil": ("#9b3d3d", "#fbeaea", "🔴"),
}


def ler_json(nome, padrao):
    caminho = PASTA / nome
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else padrao


def resumo(c):
    """Linhas curtas (emoji, rótulo, valor) e um trecho do texto."""
    linhas = []
    if c["vagas"]:
        linhas.append(("🎯", "Vagas", str(c["vagas"])))
    if c["cargos"]:
        linhas.append(("💼", "Cargos", encurtar(c["cargos"], 140)))
    if c["escolaridade"]:
        linhas.append(("🎓", "Escolaridade", c["escolaridade"]))
    if c.get("banca"):
        linhas.append(("🏢", "Banca", c["banca"]))
    if c["prazo"]:
        linhas.append(("🗓️", "Inscrições até", c["prazo"]))
    return linhas, encurtar(c["texto"], 180)


def encurtar(texto, limite):
    return texto[:limite].rsplit(" ", 1)[0] + "…" if len(texto) > limite else texto


def emoji_do_orgao(nome):
    nome = filtros.simples(nome)
    for padrao, emoji in (("saude|hospital|coren|crm", "🏥"), ("universidade|instituto federal|educacao|escola", "📚"),
                          ("policia|guarda|bombeiro|pm[a-z]{2}", "🛡️"), ("tribunal|trf|trt|defensoria|ministerio publico", "⚖️"),
                          ("prefeitura|camara", "🏛️")):
        if re.search(r"\b(%s)\b" % padrao, nome):
            return emoji
    return "📄"


def preencher(modelo, valores):
    """Troca cada {{nome}} do modelo pelo valor, numa passada só."""
    return re.sub(r"\{\{(\w+)\}\}", lambda achado: valores[achado.group(1)], modelo)


def ler_modelo():
    """Devolve a página e o bloco de cada concurso, ambos de email_modelo.html."""
    arquivo = (PASTA / "email_modelo.html").read_text(encoding="utf-8")
    pagina, cartao_modelo = arquivo.split("<!--INICIO_CARTAO")
    return pagina, cartao_modelo.split("FIM_CARTAO-->")[0]


def cartao(c, modelo):
    e = html.escape
    linhas, frase = resumo(c)
    nivel = filtros.dificuldade(c)
    cor, fundo, bolinha = CORES[nivel]
    detalhes = "".join(
        '<p style="margin:0 0 6px;font-size:15px;line-height:24px;color:#55555f;">%s <strong>%s:</strong> %s</p>'
        % (emoji, rotulo, e(valor)) for emoji, rotulo, valor in linhas)
    return preencher(modelo, {
        "cor": cor, "fundo": fundo, "bolinha": bolinha, "nivel": nivel,
        "emoji": emoji_do_orgao(c["orgao"]), "titulo": e(c["orgao"]),
        "salario": e("Até " + c["salario"] if c["salario"] else "Salário: ver edital"),
        "detalhes": detalhes, "frase": e(frase),
        "link": e(c["url"], quote=True), "fonte": e(c["fonte"]),
    })


def montar_email(concursos, perfil, avisos):
    pagina, cartao_modelo = ler_modelo()
    onde = "%s - %s e região" % (perfil["cidade"], perfil["uf"])
    if concursos:
        miolo = "\n".join(cartao(c, cartao_modelo) for c in concursos)
        quantos = "1 concurso novo" if len(concursos) == 1 else "%d concursos novos" % len(concursos)
        subtitulo = "Separei %s para %s. Leitura rápida, um por bloco. 👇" % (quantos, onde)
    else:
        miolo = ('<p style="margin:0;padding:32px 0;border-top:1px solid #ecebe7;font-size:16px;line-height:26px;">'
                 '😴 Nenhum concurso novo hoje. Amanhã eu procuro de novo!</p>')
        subtitulo = "Dia tranquilo para %s." % onde
    return preencher(pagina, {
        "subtitulo": html.escape(subtitulo), "cartoes": miolo,
        "avisos": "".join("⚠️ %s<br>" % html.escape(a) for a in avisos),
    })


# No PC, a senha fica neste arquivo FORA da pasta do projeto, para nunca ir ao GitHub.
ARQUIVO_SEGREDO = Path.home() / "segredo_concursos.txt"


def ler_segredos():
    """Usa os Secrets do GitHub ou, no PC, o arquivo segredo_concursos.txt."""
    valores = {}
    if ARQUIVO_SEGREDO.exists():
        for linha in ARQUIVO_SEGREDO.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            nome, igual, valor = linha.partition("=")
            if igual:
                valores[nome.strip()] = valor.strip()
    for nome in ("EMAIL_REMETENTE", "SENHA_APP", "EMAIL_DESTINO"):
        if os.environ.get(nome):
            valores[nome] = os.environ[nome].strip()
    if not valores.get("EMAIL_REMETENTE") or not valores.get("SENHA_APP"):
        sys.exit("Falta o e-mail ou a senha de app. No PC, rode configurar_email.bat, "
                 "preencha e salve. No GitHub, confira os Secrets.")
    return valores


def enviar(corpo, assunto):
    segredos = ler_segredos()
    remetente = segredos["EMAIL_REMETENTE"]
    senha = segredos["SENHA_APP"].replace(" ", "")
    destino = segredos.get("EMAIL_DESTINO") or remetente
    mensagem = EmailMessage()
    mensagem["Subject"] = assunto
    mensagem["From"] = remetente
    mensagem["To"] = destino
    mensagem.set_content("Abra este e-mail em um leitor que mostre HTML.")
    mensagem.add_alternative(corpo, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as servidor:
        try:
            servidor.login(remetente, senha)
        except smtplib.SMTPAuthenticationError:
            sys.exit("O Gmail recusou o e-mail ou a senha. Use a senha de APP (16 letras), "
                     "não a senha normal, e confira o e-mail.")
        servidor.send_message(mensagem)


def main():
    perfil = ler_json("config.json", {})
    if not perfil.get("cidade"):
        sys.exit("Perfil vazio. Rode primeiro 'Configurar meu perfil'.")
    teste = "--teste" in sys.argv  # busca de verdade, mas não envia nem grava memória
    teste_email = "--teste-email" in sys.argv  # envia um e-mail de teste, sem gravar memória
    if teste_email:
        ler_segredos()  # avisa logo se faltar a senha, antes de buscar
    memoria = {} if teste or teste_email else ler_json("enviados.json", {})
    marca = hashlib.sha256(json.dumps(perfil, sort_keys=True).encode()).hexdigest()[:12]
    enviados = memoria.get("enviados", {})
    # Se o perfil mudar, os descartados são avaliados de novo.
    descartados = memoria.get("descartados", {}) if memoria.get("perfil") == marca else {}
    hoje = datetime.now(timezone(timedelta(hours=-3))).date()
    cidades = filtros.cidades_da_regiao(perfil["cidade"], perfil["uf"])
    print("Cidades da sua região:", ", ".join(cidades))

    candidatos, avisos, funcionando = [], [], 0
    for nome, funcao in (("PCI Concursos", lambda: buscar.buscar_pci(perfil["uf"])),
                         ("JC Concursos", buscar.buscar_jc)):
        try:
            achados = funcao()
            print(nome, "->", len(achados), "concursos lidos")
            candidatos += achados
            funcionando += 1
        except Exception as erro:
            print(nome, "falhou:", erro)
            avisos.append("A fonte %s não respondeu hoje." % nome)
    if not funcionando:
        sys.exit("Nenhuma fonte respondeu. Nada foi enviado.")

    escolhidos, vistos = [], set()
    for c in candidatos:
        url = c["url"]
        if url in vistos or url in enviados or url in descartados:
            continue
        vistos.add(url)
        if len(escolhidos) >= MAXIMO_POR_EMAIL:
            break  # o restante fica para amanhã
        if not (filtros.no_prazo(c, hoje)
                and filtros.atende_escolaridade(c, perfil["escolaridade"])
                and filtros.atende_salario(c, perfil.get("salario_minimo", 0))):
            continue
        try:
            buscar.detalhar(c)
        except Exception as erro:
            print("Não abri", url, erro)
            continue
        if (filtros.atende_local(c, cidades, perfil["uf"])
                and filtros.atende_area(c, perfil["areas"])
                and filtros.atende_idade(c, perfil["idade"])):
            escolhidos.append(c)
        else:
            descartados[url] = str(hoje)

    print(len(escolhidos), "concursos para enviar")
    if teste:
        (PASTA / "exemplo_email.html").write_text(montar_email(escolhidos, perfil, avisos), encoding="utf-8")
        for c in escolhidos:
            print(" -", c["orgao"], "|", c["cargos"] or "(ver texto)", "|", c["url"])
        print("Modo teste: nada foi enviado. Abra o arquivo exemplo_email.html")
        return
    if teste_email:
        enviar(montar_email(escolhidos, perfil, avisos), "[TESTE] Radar de Concursos")
        print("E-mail de teste enviado! Olhe a caixa de entrada e o spam.")
        return
    if escolhidos or perfil.get("avisar_sem_novidades", True):
        assunto = ("📋 %d concurso(s) novo(s) para você" % len(escolhidos)
                   if escolhidos else "Nenhum concurso novo hoje")
        enviar(montar_email(escolhidos, perfil, avisos), assunto)
        print("E-mail enviado!")

    # Só grava a memória depois que o envio deu certo.
    enviados.update({c["url"]: str(hoje) for c in escolhidos})
    limite = str(hoje - timedelta(days=180))
    memoria = {
        "ultima_execucao": str(hoje),
        "perfil": marca,
        "enviados": {u: d for u, d in enviados.items() if d >= limite},
        "descartados": {u: d for u, d in descartados.items() if d >= limite},
    }
    (PASTA / "enviados.json").write_text(json.dumps(memoria, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
