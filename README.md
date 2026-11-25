# API IAMGR

API em FastAPI que serve as janelas e sessões de condução guardadas em PostgreSQL.

## Requisitos

- [Git](https://git-scm.com/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/), que instala o Python 3.13 e as dependências

Para instalar o uv:

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Depois de instalar, abre um terminal novo para o comando `uv` ficar disponível.

## Instalação

```bash
git clone https://github.com/LAI-IAMGR/api.git
cd api
uv sync
```

## Configuração

Cria o ficheiro `.env` a partir do exemplo:

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

Preenche o `.env` com os dados da base de dados, que deves pedir a alguém da equipa:

| Variável | Descrição |
|---|---|
| `DB_HOST` | Endereço do servidor |
| `DB_PORT` | Porta (por omissão, `5432`) |
| `DB_NAME` | Nome da base de dados |
| `DB_USER` | Utilizador |
| `DB_PASSWORD` | Palavra-passe |
| `DB_SSLMODE` | Modo SSL (por omissão, `require`) |

O `.env` tem credenciais e é ignorado pelo Git, por isso não o partilhes nem o adiciones ao repositório.

## Executar

```bash
uv run fastapi dev app/main.py
```

A API fica disponível em http://localhost:8000 e reinicia sozinha quando alteras o código.

Para confirmar que está tudo a funcionar:

- http://localhost:8000/docs mostra a documentação interativa com todos os endpoints.
- http://localhost:8000/health/db devolve `"status": "ok"` se a ligação à base de dados estiver correta.

## Executar com Docker

Em alternativa ao uv, só precisas do [Docker](https://docs.docker.com/get-started/get-docker/) e do mesmo `.env`
(ver [Configuração](#configuração)):

```bash
docker compose up --build
```

A API fica em http://localhost:8000, tal como com o uv, mas sem recarregar quando alteras o código: volta a correr o
comando para reconstruir a imagem. Para a correr em segundo plano, junta `-d`, e para a parar usa `docker compose down`.

O `.env` não entra na imagem: o Compose passa as variáveis ao contentor quando arranca. Sem Compose:

```bash
docker build -t iamgr-api .
docker run --rm -p 8000:8000 --env-file .env iamgr-api
```

O contentor ouve na porta da variável `PORT` (por omissão, `8000`). O `docker compose ps` mostra o estado
`healthy` quando o `/health/db` responde.

## Dados

As janelas vêm do treino não supervisionado (`python pipeline.py run` em `research-lab/unsupervised_training`).
Depois de o correr:

```bash
uv run python -m scripts.load_janelas --replace
```

Lê `../research-lab/shared/datasets/previsoes/previsoes_nao_supervisionado.csv` (outro ficheiro com `--csv`) e
substitui a tabela `janelas`. Cada janela é uma passagem de um veículo por um troço de estrada e tem dois alvos,
cada um com a previsão (`_pred`, `_conf`, `_modelo`, `_cluster`) e a label antiga das regras (`_label`, só para
comparar):

| Alvo | Classes previstas |
|---|---|
| `road_condition` | `good`, `poor` (`fair` só com 3 clusters), `unknown` |
| `traffic_flow` | `stopped`, `stop_and_go`, `slow`, `urban_flow`, `road_flow`, `highway_flow`, `unknown` |

As previsões são decididas **por estrada**, não por viagem: todas as passagens pelo mesmo segmento de 200 m
(`road_segment_id`) têm o mesmo `road_condition` (o road profile, de todas as sessões que o percorreram), e todas as
passagens pelo mesmo segmento à mesma hora têm o mesmo `traffic_flow`. `<alvo>_window_pred` guarda a classe que essa
passagem teria sozinha. `unknown` (com `_conf` 0) é um segmento percorrido em poucas sessões. Abaixo de `CONF_MIN`
(0.5; variável de ambiente) a API conta a previsão como `unknown`.

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/health/db` | Verifica a ligação à base de dados |
| `GET` | `/roads` | Estradas (`road_ref`, ex. A13, IC2) com pelo menos um segmento classificado, das mais percorridas para as menos |
| `GET` | `/roads/{road_ref}?limit=20&offset=0` | Perfil da estrada, os seus segmentos e uma página das sessões que a percorreram |

A descrição OpenAPI para o front end gerar os tipos ou o cliente está em [`openapi.json`](openapi.json) (a API também
a serve em `/openapi.json`). Depois de mudar uma rota ou um schema, gerar outra vez:

```bash
uv run python -m scripts.export_openapi
```

Uma estrada é medida sobre as suas **passagens classificadas** (segmento com `road_condition` diferente de `unknown`
e confiança ≥ `CONF_MIN`); as passagens sem `road_ref` não entram em nenhuma estrada. Como o estado do piso é
decidido por segmento, uma estrada tem a **parte dos seus segmentos** em cada classe, e não uma só classe.

O detalhe tem:

| Campo | O que é |
|---|---|
| `road_condition`, `main_road_condition` | parte dos segmentos (≈ do comprimento) em cada classe, e a classe da maioria |
| `road_condition_profile` | `median_confidence`; `pass_agreement`, a parte das passagens cuja classe sozinha já era a do segmento (quanto as sessões concordam antes do road profile as igualar); a rugosidade mediana dos segmentos de cada classe |
| `traffic_flow`, `traffic_by_hour` | parte das passagens em cada classe de tráfego, no total e por hora do dia (hora de Lisboa) |
| `speed_kmh` | velocidade média das passagens: mediana, p25–p75, p85 (a velocidade de operação), limite mediano e parte do tempo acima do limite |
| `roughness` | rugosidade das passagens (índice das regras antigas): mediana e p25–p75 |
| `segments` | cada segmento classificado com a sua classe, confiança, sessões do perfil, tráfego mais comum e ponto central, para desenhar no mapa |
| `sessions` | página (`total`, `limit`, `offset`, `items`) das sessões, das mais recentes para as mais antigas, cada uma com as suas passagens na estrada, a classe que tiveram sozinhas e quanto concordam com os segmentos |

## Estrutura do projeto

```text
app/
  api/           Rotas: só recebem o pedido HTTP e chamam um serviço
  core/          Configuração
  db/            Ligação à base de dados
  models/        Modelos SQLAlchemy
  repositories/  Consultas à base de dados (todo o SQL está aqui)
  schemas/       Schemas Pydantic
  services/      Lógica: que estradas entram, contagens em partes, detalhe de uma estrada, erros 404
  main.py        Aplicação FastAPI
scripts/         Scripts de manutenção
```

## Problemas comuns

- **Erro de validação com `DB_HOST`, `DB_NAME`, `DB_USER` ou `DB_PASSWORD` ao arrancar:** o `.env` não existe, está incompleto ou não estás na pasta do projeto.
- **`/health/db` devolve erro:** confirma os dados no `.env` e a tua ligação à internet.
- **`uv` não é reconhecido:** abre um terminal novo depois de o instalares.
