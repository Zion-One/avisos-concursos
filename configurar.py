"""Grava o seu perfil em config.json.

No PC: dê dois cliques em configurar.bat e responda escolhendo números.
No GitHub: o formulário envia as respostas por variáveis de ambiente.
"""

import json
import os
import re
from pathlib import Path

import filtros

ESCOLARIDADES = {
    "fundamental": "Ensino Fundamental",
    "medio": "Ensino Médio",
    "tecnico": "Curso Técnico",
    "superior": "Faculdade (Ensino Superior)",
}
SALARIOS = {
    0: "Sem mínimo (mostrar todos)",
    2000: "A partir de R$ 2.000",
    3000: "A partir de R$ 3.000",
    5000: "A partir de R$ 5.000",
}
ESTADOS = ("AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO").split()


def escolher(pergunta, opcoes, varias=False):
    """Mostra uma lista numerada e devolve o que a pessoa marcou."""
    chaves = list(opcoes)
    print("\n" + pergunta)
    for numero, chave in enumerate(chaves, 1):
        print("  %2d) %s" % (numero, opcoes[chave]))
    dica = "Digite os números separados por vírgula (ex.: 1,3): " if varias else "Digite o número: "
    while True:
        resposta = [n for n in re.split(r"[\s,;.]+", input(dica)) if n]
        if resposta and all(n.isdigit() and 1 <= int(n) <= len(chaves) for n in resposta):
            if varias or len(resposta) == 1:
                marcadas = list(dict.fromkeys(chaves[int(n) - 1] for n in resposta))
                return marcadas if varias else marcadas[0]
        print("Não entendi. Use só os números da lista.")


def perguntar_idade():
    while True:
        resposta = input("\nQual a sua idade? ").strip()
        if resposta.isdigit() and 14 <= int(resposta) <= 90:
            return int(resposta)
        print("Digite só o número, por exemplo: 23")


def perguntar():
    print("=== Configurar meu perfil ===")
    idade = perguntar_idade()
    escolaridade = escolher("Qual a sua escolaridade completa?", ESCOLARIDADES)
    areas = escolher("Quais áreas te interessam? Pode marcar várias.",
                     {"qualquer": "Qualquer área (mostrar tudo)", **filtros.NOMES_AREAS}, varias=True)
    salario = escolher("Qual o salário mínimo que você aceita?", SALARIOS)
    uf = escolher("Em qual estado você mora?", {sigla: sigla for sigla in ESTADOS})
    while True:
        cidade = input("\nQual o nome da sua cidade? ").strip()
        try:
            filtros.cidades_da_regiao(cidade, uf)
            break
        except ValueError as erro:
            print(erro)
    return {"idade": idade, "areas": areas, "escolaridade": escolaridade,
            "salario_minimo": salario,
            "cidade": cidade, "uf": uf, "avisar_sem_novidades": True}


def do_github():
    areas = [a for a in filtros.NOMES_AREAS if os.environ.get("AREA_" + a.upper()) == "true"]
    perfil = {
        "idade": int(os.environ["IDADE"].strip()),
        "areas": areas or ["qualquer"],  # nada marcado = mostrar tudo
        "escolaridade": os.environ["ESCOLARIDADE"].strip(),
        "salario_minimo": int(os.environ.get("SALARIO") or 0),
        "cidade": os.environ["CIDADE"].strip(),
        "uf": os.environ["UF"].strip().upper(),
        "avisar_sem_novidades": os.environ.get("AVISAR", "true") == "true",
    }
    # Confere a cidade antes de salvar (dá erro se estiver escrita errada).
    filtros.cidades_da_regiao(perfil["cidade"], perfil["uf"])
    return perfil


if __name__ == "__main__":
    perfil = do_github() if "IDADE" in os.environ else perguntar()
    caminho = Path(__file__).parent / "config.json"
    caminho.write_text(json.dumps(perfil, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nPerfil salvo!", perfil)
