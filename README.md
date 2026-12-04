# DevOps Market Python

Mini mercado web para a disciplina de Integração DevOps, feito em Python para facilitar execução em laboratório.

O frontend usa Flask + Jinja. O backend usa Flask API. O banco é SQLite com SQLAlchemy.

## Primeira execução

```bash
python -m pip install -r requirements-dev.txt
python tasks.py db-seed
python tasks.py dev
```

Acesse `http://localhost:3000`.

## Comandos base para CI dos alunos

```bash
python -m pip install -r requirements-dev.txt
python tasks.py lint
python tasks.py test
python tasks.py build
python tasks.py docker-build
python tasks.py smoke
```

O comando `build` em Python faz uma construção/validação com `compileall`, garantindo que o código importa e compila para bytecode. O Dockerfile também tem um stage `builder`.

## Docker

```bash
docker compose up --build
```

Para preview em outra porta:

```bash
PORT=3101 docker compose up --build
```

## Features

```bash
python tasks.py feature-create product-search
python tasks.py feature-check product-search
```

Cada feature fica em um pacote Python. Slugs com hífen viram pasta com underscore.

```text
app/features/product_search/
  manifest.py
  routes.py
  service.py
  templates/
  tests/
  README.md
```

## Core protegido

Não altere `app/core/*` para implementar uma feature comum. O aluno deve trabalhar em `app/features/<slug>`.

## CI/CD (DevSecOps)

O workflow `DevSecOps CI` (`.github/workflows/ci.yml`) roda em todo PR e push para a `main`. Todo PR passa por lint, testes, varreduras de segurança e análise do SonarQube Cloud. Cada push na `main` publica a imagem no Docker Hub e dispara o deploy no Render.

```text
PR ou push na main
  └─ DevSecOps CI (.github/workflows/ci.yml)
       ├─ lint ─ test ─ build ─┐
       ├─ secret-scan ─────────┴─ release ─┬─ (PR) sonarqube ─ SonarQube Cloud
       │                                   └─ (push na main) Docker Hub :<sha7> e :latest
       │                                          └─ deploy ─ deploy hook do Render (:latest)
```

| Job | O que faz | Quando roda |
| --- | --- | --- |
| `lint` | `python tasks.py lint` (ruff), com Python 3.12 | PR e push na `main` |
| `test` | `python tasks.py test` (pytest), com Python 3.12 | Depois de `lint` |
| `secret-scan` | [gitleaks](https://github.com/gitleaks/gitleaks) procura senhas, tokens e chaves em todo o histórico | PR e push na `main` |
| `build` | `python -m compileall -q app scripts tasks.py`, com Python 3.12 | Depois de `test` |
| `release` | Faz o build da imagem e roda o [Trivy](https://github.com/aquasecurity/trivy) procurando vulnerabilidades HIGH ou CRITICAL com correção. Em PR, só reporta e não bloqueia; no push na `main`, falha se encontrar alguma. No push na `main`, publica `<DOCKERHUB_USERNAME>/minimercadob:<sha7>` e `:latest` no Docker Hub | Depois de `build` e `secret-scan` |
| `deploy` | Chama o deploy hook do Render, que baixa a `:latest` e sobe o serviço | Só no push na `main`, depois de `release` |
| `sonarqube` | Análise estática do [SonarQube Cloud](https://sonarcloud.io) (configuração em `sonar-project.properties`) | Só em PR, depois de todos os outros jobs |

Para voltar a uma versão anterior, aponte o serviço no Render para a tag `:<sha7>` desejada.

### Configuração no GitHub

| Nome | Tipo | Valor |
| --- | --- | --- |
| `DOCKERHUB_USERNAME` | Variable | Usuário do Docker Hub |
| `DOCKERHUB_TOKEN` | Secret | Personal access token do Docker Hub com permissão *Read & Write* |
| `RENDER_DEPLOY_HOOK_URL` | Secret | URL do deploy hook do serviço no Render (Settings → Deploy Hook) |
| `SONAR_TOKEN` | Secret | Token gerado no SonarQube Cloud |

### Segurança

- **Token de acesso, não senha:** o login no Docker Hub usa um personal access token, que pode ser revogado sem trocar a senha da conta.
- **Deploy hook como secret:** quem tem a URL do hook consegue disparar deploys, por isso ela fica só nos secrets do GitHub.
- **Push e deploy só na `main`:** PRs fazem build e scan da imagem, mas nunca a publicam.

### Rodar as verificações localmente

```bash
python tasks.py lint
python tasks.py test
docker build -t devops-market-python .
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy image --severity CRITICAL,HIGH --ignore-unfixed devops-market-python
docker run --rm -v "$PWD":/repo zricethezav/gitleaks detect --source /repo
```

Novas pipelines de alunos continuam em `.github/workflows/<nome-do-aluno-ou-feature>.yml`, usando os comandos base acima.
