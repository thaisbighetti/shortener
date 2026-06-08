# Encurtador de URLs

Uma API de encurtamento de URLs de alta performance desenvolvida com FastAPI, utilizando MongoDB para persistência, Redis para camada de cache resiliente e o ecossistema Prometheus/Grafana para observabilidade completa.

## 🚀 Tecnologias

* **FastAPI** (Python 3.13)
* **MongoDB** (com pooling de conexões otimizado)
* **Redis** (Cache de redirecionamento com expiração)
* **Prometheus & Grafana** (Métricas de infraestrutura e aplicação)

---

## 🛠️ Como Executar (Atalhos com Make)

O projeto está totalmente conteinerizado. Utilize os comandos do `Makefile` para gerenciar o ambiente:

```bash
# Iniciar todos os serviços (API, Banco, Cache e Monitoramento)
make up

# Acompanhar os logs dos containers em tempo real
make logs

# Reiniciar os serviços rapidamente
make restart

# Derrubar o ambiente e parar os containers
make down
```

A API estará disponível imediatamente em `http://localhost:8000`.

---

## 🧪 Testes Unitários e Cobertura

A suíte de testes está configurada com mocks isolados e possui 100% de cobertura de código. Para executar os testes dentro do container ativo, utilize:

```bash
make test
```

---

## 📌 Rotas da API

### URLs
* `POST /v1/urls` — Encurta uma nova URL original.
* `GET /v1/urls/{shortKey}` — Recupera metadados e o contador de acessos (`hits`).
* `DELETE /v1/urls/{shortKey}` — Remove a URL do banco e limpa o cache do Redis.
* `GET /v1/{shortKey}` — Redireciona para a URL de destino (utiliza cache dinâmico).

### Sistema
* `GET /health` — Healthcheck detalhado da API, MongoDB e Redis (Retorna `200 OK` ou `503 Service Unavailable`).
* `GET /metrics` — Endpoint exposto com as métricas brutas no formato OpenMetrics para o Prometheus.

---

## 🚀 Como Enviar Testes via /docs (Swagger UI)

O FastAPI gera uma interface interativa em **`http://localhost:8000/docs`** para testar os endpoints diretamente pelo navegador.

### Fluxo Completo de Testes:

#### 1. Criar uma URL curta (`POST /v1/urls`)
* Expanda o endpoint `POST /v1/urls` e clique em **"Try it out"**.
* No campo **Request body**, envie a URL desejada:
  ```json
  {
    "original_url": "[https://www.google.com](https://www.google.com)"
  }
  ```
* Clique em **"Execute"** e copie a `"short_key"` gerada na resposta (ex: `0VEYoz`).

#### 2. Testar o Redirecionamento (`GET /v1/{shortKey}`)
* **⚠️ ATENÇÃO (Nota sobre NetworkError):** Se você tentar executar o redirecionamento diretamente pelo botão "Execute" do Swagger, o navegador tentará seguir o link via JavaScript (`fetch`). Como o site de destino (ex: Google) bloqueia requisições de *localhost* por segurança (CORS), o Swagger exibirá o erro `TypeError: NetworkError`.
* **Forma Correta de Testar:** Copie a URL gerada pelo Swagger (ex: `http://localhost:8000/v1/0VEYoz`) e **cole-a diretamente em uma nova aba do seu navegador**. O redirecionamento nativo funcionará instantaneamente e computará o acesso.

#### 3. Consultar Métricas e Acessos (`GET /v1/urls/{shortKey}`)
* Expanda o endpoint `GET /v1/urls/{shortKey}` e clique em **"Try it out"**.
* Cole a `shortKey` criada no campo de parâmetro e clique em **"Execute"**.
* O JSON de resposta trará os metadados da URL e o número exato de vezes que ela foi acessada no campo `"hits"`.

#### 4. Deletar a URL (`DELETE /v1/urls/{shortKey}`)
* Expanda o endpoint `DELETE /v1/urls/{shortKey}` e clique em **"Try it out"**.
* Insira a chave no campo de parâmetro e clique em **"Execute"**.
* O sistema removerá o registro do MongoDB e limpará a chave correspondente do cache do Redis, garantindo que o link não funcione mais.

---

## 📊 Como Visualizar o Dashboard de Métricas (Grafana)

O Grafana centraliza os dados coletados do endpoint `/metrics` e exibe a saúde do ecossistema em tempo real.

1. Acesse **`http://localhost:3000`** no seu navegador.
2. Insira as credenciais padrão:
   * **Usuário:** `admin` | **Senha:** `admin` *(Clique em "Skip" para pular a troca de senha)*.
3. No menu lateral esquerdo, vá em **Dashboards** e selecione **Shortener App Metrics**.

> 💡 **Dica de Monitoramento:** Para visualizar os picos de tráfego, latência p95 e a estabilização das conexões do MongoDB enquanto você faz os testes acima, mude o seletor de tempo no canto superior direito do Grafana para **"Last 5 minutes"** e defina o *auto-refresh* para **"5s"**.