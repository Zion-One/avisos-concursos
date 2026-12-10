# 📢 Avisador de Concursos

Robô que busca concursos públicos todo dia e envia um resumo por e-mail, sem precisar deixar o computador ligado.

## O que ele faz
- Busca concursos novos no PCI Concursos e no JC Concursos
- Filtra por área (TI, administrativa e segurança) e por região
- Envia um e-mail diário às 7h com as novidades
- Não repete concursos já avisados

## Tecnologias
- Python (busca e filtro dos dados)
- GitHub Actions (execução automática diária na nuvem)
- GitHub Secrets (senhas guardadas com segurança, fora do código)
- Gmail (envio dos avisos)

## Por que criei
Para não perder prazos de inscrição em concursos. Automatizei uma tarefa que eu fazia manualmente todos os dias, desenvolvendo com apoio do Claude Code (IA para programação).
