# skill-unhobbling

Feito por **Felipe de Freitas** — https://github.com/fdfreitas88/skill-unhobbling

Uma skill do Claude que audita todas as skills e plugins instalados e gera o relatório HTML "Skill Unhobbling": o que cada skill faz, quem a criou, última revisão, frequência de uso, prontidão para o modelo atual, o que está obsoleto ou duplicado, um relatório de segurança (varredura local + busca web) e botões de decisão por skill cujo resultado é colado de volta para ser executado.

## Instalação

1. Baixe/clone este repositório.
2. Copie a pasta para o diretório de skills do Claude (ex.: `~/.claude/skills/skill-unhobbling`) ou empacote como `.skill` (zip da pasta).
3. Peça ao Claude: "audite minhas skills".

## Uso

Veja `SKILL.md` para o fluxo completo (inventário, uso, varredura de segurança, avaliação, relatório, decisões). Os scripts em `scripts/` só leem; nada é alterado sem as decisões coladas pelo dono.

## Crédito ao autor

Todo relatório gerado e toda versão derivada desta skill devem manter a referência ao autor: **Felipe de Freitas — https://github.com/fdfreitas88/skill-unhobbling**.
