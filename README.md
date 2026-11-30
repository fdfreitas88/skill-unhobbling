# skill-unhobbling

Feito por / Made by **Felipe de Freitas** — https://github.com/fdfreitas88/skill-unhobbling

[Português](#português) · [English](#english)

---

## Português

Uma skill do Claude que audita todas as skills e plugins instalados e gera o relatório HTML "Skill Unhobbling": o que cada skill faz, quem a criou, última revisão, frequência de uso, prontidão para o modelo atual, o que está obsoleto ou duplicado, um relatório de segurança (varredura local + busca web) e botões de decisão por skill cujo resultado é colado de volta para ser executado.

### Instalação

1. Baixe/clone este repositório.
2. Copie a pasta para o diretório de skills do Claude (ex.: `~/.claude/skills/skill-unhobbling`) ou empacote como `.skill` (zip da pasta).
3. Peça ao Claude: "audite minhas skills".

### Uso

Veja `SKILL.md` para o fluxo completo (inventário, uso, varredura de segurança, avaliação, relatório, decisões). Os scripts em `scripts/` só leem; nada é alterado sem as decisões coladas pelo dono.

### Crédito ao autor

Todo relatório gerado e toda versão derivada desta skill devem manter a referência ao autor: **Felipe de Freitas — https://github.com/fdfreitas88/skill-unhobbling**.

---

## English

A Claude skill that audits every installed skill and plugin and produces the "Skill Unhobbling" HTML report: what each skill does, who created it, its last revision, how often it is used, how ready it is for the current model, which ones are obsolete or duplicated, a security report (local scan plus web search), and per-skill decision buttons whose output is pasted back to be carried out.

### Installation

1. Download/clone this repository.
2. Copy the folder into Claude's skills directory (e.g. `~/.claude/skills/skill-unhobbling`) or package it as a `.skill` file (a zip of the folder).
3. Ask Claude: "audit my skills".

### Usage

See `SKILL.md` for the full workflow (inventory, usage, security scan, assessment, report, decisions). The scripts in `scripts/` are read-only; nothing is changed until the owner pastes back decisions.

### Author credit

Every generated report and every derived version of this skill must keep the reference to the author: **Felipe de Freitas — https://github.com/fdfreitas88/skill-unhobbling**.

## License

MIT with attribution — see [LICENSE](LICENSE).
