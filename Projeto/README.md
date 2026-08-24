# Sistema de Apostas nos Jogos da Copa do Mundo 2026

API REST que implementa as histórias de usuário do desafio (HU1-HU10,
HA1-HA5), usando arquitetura em camadas:

```
main.py            → ponto de entrada FastAPI + tratamento de erros
rotas/              → camada de apresentação (endpoints HTTP)
schemas/            → contratos Pydantic de entrada/saída da API
estrutura/servicos/ → regras de negócio (idade mínima, senha, saldo, odds...)
estrutura/repositorios/ → acesso a dados (Repository Pattern sobre SQLAlchemy)
banco/              → models SQLAlchemy, enums e configuração do banco
api/                → cliente + mapper da API externa football-data.org
```

## Como rodar

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# edite o .env:
# - FOOTBALL_DATA_API_KEY: chave gratuita de https://www.football-data.org/client/register
#   (só necessária para /partidas/sincronizar-copa e /partidas/atualizar-resultados)
# - ADMIN_API_KEY: qualquer chave forte que você escolher, ex:
#   python -c "import secrets; print(secrets.token_urlsafe(32))"

uvicorn main:app --reload
```

Abra **http://127.0.0.1:8000/docs** — o Swagger é gerado automaticamente
pelo FastAPI e já permite testar todos os endpoints direto do navegador.
Nas rotas marcadas como admin, clique em "Authorize" no topo da página e
informe a `ADMIN_API_KEY` do seu `.env` (o Swagger já reconhece o header
`X-Admin-Key` automaticamente).

## Autenticação de administrador

As rotas que afetam todo mundo (criar/finalizar partida, sincronizar com
a API externa, listar todos os usuários, buscar por CPF, ver apostas de
uma partida) exigem o header `X-Admin-Key` com o valor de `ADMIN_API_KEY`.
Sem ele, ou com a `ADMIN_API_KEY` errada, a API responde `401`. Se o
servidor subir sem `ADMIN_API_KEY` configurada, essas rotas respondem
`500` em vez de ficar abertas por engano.

```bash
curl -X POST http://127.0.0.1:8000/partidas/1/finalizar \
  -H "X-Admin-Key: sua_chave_aqui" \
  -H "Content-Type: application/json" \
  -d '{"resultado": "vitoria1"}'
```

É uma autenticação simples de propósito (API key fixa, não login com
sessão/JWT) — suficiente pra proteger o desafio, mas numa aplicação real
o próximo passo seria um login de verdade contra a tabela `Administrador`
já existente em `banco/models.py`.

## Endpoints principais

| História | Método | Rota |
|---|---|---|
| HU1 - cadastro (com auto-login) | `POST` | `/usuarios` |
| — login | `POST` | `/auth/login` |
| — logout | `POST` | `/auth/logout` |
| HU2 - registrar aposta | `POST` | `/apostas` |
| HU3 - status da aposta | `GET` | `/apostas/{id}/status` |
| HU4 - multiplicar aposta | `PUT` | `/apostas/{id}/multiplicar` |
| HU5 - cancelar participação | `POST` | `/usuarios/me/cancelar` |
| HU6 - trocar senha | `PUT` | `/usuarios/me/senha` |
| HU7 - histórico da seleção | `GET` | `/partidas/selecoes/{id}/historico` |
| HU8 - apostas ativas | `GET` | `/partidas/ativas` |
| HU9 - saldo | `GET` | `/usuarios/me/saldo` |
| HU10 - ranking | `GET` | `/usuarios/ranking` |
| HA1 - listar usuários | `GET` | `/usuarios` |
| HA2 - buscar por CPF | `GET` | `/usuarios/cpf/{cpf}` |
| HA3 - apostas de uma partida | `GET` | `/apostas/partida/{id}` |
| HA5 - odds e apostadores da partida | `GET` | `/apostas/partida/{id}/odds` |
| HA4 - criar partida manual | `POST` | `/partidas` |
| HA4 - sincronizar Copa 2026 | `POST` | `/partidas/sincronizar-copa` |
| — | `POST` | `/partidas/atualizar-resultados` |
| — | `POST` | `/partidas/{id}/finalizar` |

## Padrões de projeto aplicados

- **Repository Pattern** (`estrutura/repositorios/`): `BaseRepository`
  genérico com CRUD comum; cada entidade especializa só as consultas
  próprias do seu domínio (`UsuarioRepository`, `PartidaRepository`...).
- **Camadas / Separation of Concerns**: `rotas` (apresentação/HTTP) →
  `estrutura/servicos` (regras de negócio) → `estrutura/repositorios`
  (acesso a dados) → `banco` (persistência). Cada camada só conhece a
  camada imediatamente abaixo.
- **Dependency Injection**: a sessão do banco (`get_db`) e a autenticação
  de admin (`verificar_admin`) são injetadas via `Depends()` do FastAPI
  em vez de instanciadas dentro de cada rota.
- **Singleton implícito**: `engine` e `SessionLocal` (`banco/database.py`)
  são criados uma única vez no import do módulo e reaproveitados por
  toda a aplicação.

## Autenticação de usuário (login/logout)

Diferente da autenticação de admin (API key fixa), o usuário comum loga
de verdade com login+senha e recebe um **token de sessão**:

```bash
curl.exe -s -X POST http://127.0.0.1:8000/auth/login `
  -H "Content-Type: application/json" `
  -d '{\"login\":\"ana\",\"senha\":\"Senha@123\"}'
```

Devolve `{"token": "...", "usuario": {...}}`. Use esse token em todas as
ações "minhas" (registrar aposta, ver status, multiplicar, ver saldo,
trocar senha, cancelar participação), enviando o header:

```
Authorization: Bearer <token>
```

`POST /usuarios` (cadastro) já devolve um token — auto-login, você não
precisa chamar `/auth/login` logo depois de se cadastrar. `POST /auth/logout`
invalida o token na hora. Se a conta for cancelada (`/usuarios/me/cancelar`),
todas as sessões dela são derrubadas e login deixa de funcionar.

## Roteiro de apresentação (baseado no seu Passo.md, com 2 correções)

O roteiro original tinha duas referências de número quebradas — corrigi
abaixo (12 no lugar de 13, e 17 no lugar de 11):

| # | Ação | Como fazer |
|---|---|---|
| 1 | Cadastrar Usuário1 (HU1) | `POST /usuarios` — guarda o `token` da resposta |
| 2 | Usuário1 altera senha (HU6) | `PUT /usuarios/me/senha` com o token |
| 3 | Usuário1 desloga | `POST /auth/logout` com o token |
| 4 | Admin cria uma partida (HA4) | `POST /partidas` com `X-Admin-Key` |
| 5 | Admin pesquisa dados da aposta (HA5) | `GET /apostas/partida/{id}/odds` com `X-Admin-Key` |
| 6 | Usuário1 loga com a nova senha | `POST /auth/login` com a senha trocada no passo 2 |
| 7 | Usuário1 vê resultados de uma seleção (HU7) | `GET /partidas/selecoes/{id}/historico` |
| 8 | Usuário1 vê apostas ativas (HU8) | `GET /partidas/ativas` |
| 9 | Usuário1 registra aposta (HU2) | `POST /apostas` com o novo token |
| 10 | Usuário1 vê status da aposta (HU3) | `GET /apostas/{id}/status` |
| 11 | Usuário1 multiplica a aposta (HU4) | `PUT /apostas/{id}/multiplicar` |
| 12 | Usuário1 vê saldo (HU9) | `GET /usuarios/me/saldo` |
| — | Repete p/ Usuário2: ações 1, 9, 10, 12 | cadastro, aposta, status, saldo |
| 14 | Admin lista todos os usuários (HA1) | `GET /usuarios` com `X-Admin-Key` |
| 15 | Admin pesquisa apostas da partida (HA3) | `GET /apostas/partida/{id}` com `X-Admin-Key` |
| 16 | Admin encerra a partida | `POST /partidas/{id}/finalizar` |
| 17 | Usuário1 loga | `POST /auth/login` |
| 18 | Usuário1 vê saldo | `GET /usuarios/me/saldo` |
| 19 | Usuário1 vê ranking (HU10) | `GET /usuarios/ranking` |
| — | Repete p/ Usuário2: ações 17, 18, 19 | login, saldo, ranking |
| 21 | Usuário2 cancela participação (HU5) | `POST /usuarios/me/cancelar` |
| 22 | Admin pesquisa dados do Usuário2 (HA2) | `GET /usuarios/cpf/{cpf}` com `X-Admin-Key` |
| 23 | Usuário2 tenta logar e não consegue | `POST /auth/login` → deve responder `403` |

Testei essa sequência inteira de ponta a ponta (script automatizado) e
todos os 23 passos, incluindo o 23 falhando como esperado, se comportam
corretamente.

## Publicando no GitHub

Isso aqui é a única parte que precisa ser feita por você, com o seu
usuário do Git — não faz sentido eu simular commits em seu nome, já que
o professor está usando a *frequência real* dos commits como controle de
presença.

```bash
cd Projeto
git init
cat > .gitignore << 'EOF'
venv/
__pycache__/
*.pyc
*.db
.env
EOF
git add .
git commit -m "Estrutura inicial: models, repositórios e serviços"
# crie o repositório vazio no GitHub antes deste passo
git remote add origin https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git
git branch -M main
git push -u origin main
```

Dica para não perder pontos em "commits frequentes": ao invés de um único
commit gigante com tudo, considere separar em 3-4 commits menores e
sequenciais (ex: "models e banco", "camada de serviços", "API REST",
"autenticação admin") — reflete melhor o processo real e conta mais como
"presença" do que um único commit monolítico.

## Notas de implementação

- **Ranking (HU10):** inclui usuários inativos (que cancelaram
  participação via HU5), conforme a regra de negócio explícita do
  desafio ("o usuário permanece no ranking").
- **Odds:** recalculadas a cada nova aposta segundo a fórmula
  `1 + apostadores_do_outro_time / apostadores_do_próprio_time`.
- **Empate:** devolve os pontos em risco e não altera o contador de
  acertos de ninguém (não existe opção de apostar em empate).
- **football-data.org (free tier):** inclui a Copa do Mundo, mas com
  placar levemente atrasado (delayed scores) — `atualizar-resultados`
  pode não refletir o fim da partida no exato instante em que ela termina.
