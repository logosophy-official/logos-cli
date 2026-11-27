---
name: logos-cli-collect-skills
description: Load for the skills workflow — module skills live in src/<pkg>/skills/<slug>/SKILL.md (shipped in the wheel), logos collect:skills copies them to .agents/skills/ (gitignored, open agentskills.io standard, auto-discovered, no config needed).
---

# logos-cli: collect:skills e o padrão de skills

## Onde cada skill mora

- **Skill do módulo** (distribuída no pacote): `src/<pacote>/skills/<slug>/SKILL.md`.
  Fica dentro do `src`, entra no wheel como package data e é commitada.
- **Skill coletada no projeto**: `.agents/skills/<slug>/SKILL.md`, gerada por
  `logos collect:skills` e **não commitada** (`.agents/skills/` no `.gitignore`).

## Coletando

```bash
logos collect:skills                 # copia para <raiz>/.agents/skills/
logos collect:skills --force         # sobrescreve as existentes
logos collect:skills --target DIR    # destino alternativo
```

- O comando percorre `app.dirname` + `module.dirname` de cada módulo em
  `app.modules` + o pacote `logos_cdi`, procurando `<dirname>/skills/<slug>/`.
- Slide de saída: `<pacote>:<slug>: instalado em .agents/skills/<slug>`.

## Descoberta (sem config)

`.agents/skills/` é o caminho padrão aberto (agentskills.io) — Vibe e outros
agentes descobrem as skills nele **automaticamente**, sem `skill_paths` no
`.vibe/config.toml`. Não aponte `skill_paths` para o `src/...`: o
`collect:skills` já traz as skills do módulo para `.agents/skills`, e listar
as duas duplicaria a skill.
