---
name: logos-cli-collect-skills
description: Load for the skills workflow — module skills live in src/<pkg>/skills/<slug>/SKILL.md (shipped in the wheel), logos collect:skills copies them to .vibe/skills/ (gitignored), Vibe reads .vibe/skills via skill_paths in .vibe/config.toml.
---

# logos-cli: collect:skills e o padrão de skills

## Onde cada skill mora

- **Skill do módulo** (distribuída no pacote): `src/<pacote>/skills/<slug>/SKILL.md`.
  Fica dentro do `src`, entra no wheel como package data e é commitada.
- **Skill coletada no projeto**: `.vibe/skills/<slug>/SKILL.md`, gerada por
  `logos collect:skills` e **não commitada** (`.vibe/skills/` no `.gitignore`).

## Coletando

```bash
logos collect:skills                 # copia para <raiz>/.vibe/skills/
logos collect:skills --force         # sobrescreve as existentes
logos collect:skills --target DIR    # destino alternativo
```

- O comando percorre `app.dirname` + `module.dirname` de cada módulo em
  `app.modules` + o pacote `logos_cdi`, procurando `<dirname>/skills/<slug>/`.
- Slide de saída: `<pacote>:<slug>: instalado em .vibe/skills/<slug>`.

## Config do Vibe no projeto

`.vibe/config.toml` (commitado):

```toml
skill_paths = [".vibe/skills"]
```

Não coloque o `src/...` no `skill_paths`: o `collect:skills` já traz as skills
do módulo para `.vibe/skills`, e listar as duas duplicaria a skill.
