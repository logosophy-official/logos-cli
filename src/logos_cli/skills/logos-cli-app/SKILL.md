---
name: logos-cli-app
description: Load when wiring a logos application — main.py exposing app = Application(modules=[CLIModule(), ...]), LOGOS_APP_URL / --app-url in modulo:variavel format, project root discovery via pyproject.toml.
---

# logos-cli: montar a aplicação

O entry point `logos` (`logos_cli.management:main`) carrega a aplicação e
executa `app.get('cli.command').execute()`.

## main.py do projeto

```python
from logos_cdi.application import Application

from logos_cli import CLIModule
from meu_pacote import MeuModule

app = Application(
    modules=[
        CLIModule(),     # motor: parser, delegador e comandos cli.command:*
        MeuModule(),     # seus módulos
    ]
)
```

- `main.py` fica na raiz do projeto e **não é empacotado** no wheel.
- A raiz do projeto é descoberta subindo diretórios até achar `pyproject.toml`
  (`find_project_root`) e é adicionada ao `sys.path` — por isso o módulo do
  `LOGOS_APP_URL` precisa ser importável a partir dali.

## Apontando a aplicação

Formato `modulo:variavel` (divide no último `:`):

```bash
LOGOS_APP_URL=meu_pacote.main:app logos ping
logos --app-url meu_pacote.main:app ping     # flag equivalente (tem prioridade)
PYTHONPATH=. logos ping                       # padrão: main:app
```

- Erro comum: `ApplicationNotFound` — o módulo/variável não foi achado;
  confira `PYTHONPATH` e se o `main.py` está na raiz do projeto.
