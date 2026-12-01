# Auditor Fiscal em Lote da Calculadora RTC da Receita Federal — Simulador 2026–2033

> **Auditoria fiscal em lote (XML NF-e 55, NFC-e 65, NFS-e 91, ZIP, CSV e Excel XLSX) e Simulador Financeiro da Reforma Tributária Brasileira (2026–2033 — EC 132/2023, LC 214/2025 e NT 2026.005)** compatível com as 3 calculadoras oficiais RTC da **Receita Federal do Brasil** para **CBS, IBS, Imposto Seletivo (IS), Simples Nacional e DANFSe**.

[![Página (GitHub Pages)](https://img.shields.io/badge/Página-GitHub_Pages-10b981?style=for-the-badge&logo=githubpages&logoColor=white)](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-auditor-lote/)
[![Compatível Receita Federal](https://img.shields.io/badge/Receita_Federal-Calculadora_RTC-0ea5e9?style=for-the-badge)](https://github.com/ReceitaFederal)
[![Base Legal](https://img.shields.io/badge/LC_214%2F2025-NT_2026.005-064e3b?style=for-the-badge)](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-auditor-lote/#transicao)
[![Testes Automatizados](https://img.shields.io/badge/Pytest-25%2F25_Aprovados-10b981?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![Licença MIT](https://img.shields.io/badge/Licença-MIT-334155?style=for-the-badge)](LICENSE)

## Prévia

[![Prévia da landing page](docs/6-landing.png)](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-auditor-lote/)

> **Projeto open source independente (MIT), sem vínculo com a Receita Federal.** Usa as calculadoras abertas da Receita e não substitui consultoria tributária.

🌐 **Página (GitHub Pages):** [https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-auditor-lote/](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-auditor-lote/)

---

## Visão Geral

O **Auditor Fiscal em Lote da Calculadora RTC da Receita Federal** transforma lotes de documentos fiscais eletrônicos ou planilhas ERP em um diagnóstico executivo completo da transição para o **IVA Dual (CBS + IBS) e Imposto Seletivo (IS)**:

- **Ingestão Multiformato**:
  - **XMLs fiscais brasileiros** (`lxml` com suporte a namespaces oficiais e proteção contra XXE): NF-e (`55`), NFC-e (`65`), NFS-e Nacional (`91`) e pacotes `.zip` com dezenas ou milhares de XMLs.
  - **Planilhas ERP**: `.csv` (detecção automática de encoding UTF-8/UTF-8-BOM/Latin-1 e delimitador `;`, `,`, `\t`, `|`) e `.xlsx` (`openpyxl`) com mapeamento flexível de colunas em PT-BR e nomes técnicos.
- **Motor Híbrido `RFB_MODE=auto|live|sandbox`**:
  - Integra-se diretamente aos endpoints oficiais de observabilidade das calculadoras RTC (`calculadora-rtc-regime-regular`, `calculadora-rtc-simples-nacional`, `calculadora-rtc-gerador-danfse`) ou a uma API Gateway unificada (`RFB_GATEWAY_URL`).
  - Quando em modo `auto` (padrão) e os serviços oficiais da RFB não estão ativos localmente, executa o motor determinístico **Sandbox LC 214/2025 & NT 2026.005** com as mesmas regras fiscais:
    - **Cesta Básica Nacional** (`cClassTrib 200003`): redução de **100%** em CBS e IBS.
    - **Educação e Saúde** (`200028`, `200029`, `200030`, `200031`): redução de **60%** em CBS e IBS.
    - **Imposto Seletivo (IS)**: vigência a partir de 2027, integrando a base de cálculo de CBS e IBS (**Art. 12, §1º, IV da LC 214/2025**).
    - **Validações oficiais `REG-*` e `VSN-*`**: inclui `REG-011` (incompatibilidade NCM/NBS × `cClassTrib`, como `02013000` + `200035`), `VSN-001` (`cAtivSN` inválido), `VSN-012` (`CRT`), `VSN-024` (Fator R < 28%) e `VSN-031` (sublimite), sempre com **memória de cálculo** auditável e **plano de remediação**.
- **Curva Constitucional de Transição 2026–2033 (EC 132/2023 & LC 214/2025)**:
  - Calcula ano a ano carga legada residual (PIS/COFINS, ICMS/ISS), CBS, IBS (UF + Municipal), IS, compensação do ano-teste 2026, alíquota efetiva, delta financeiro vs legado e comparativo **Regime Geral vs Simples Nacional (DAS Integral e Simples Híbrido — Art. 41 LC 214/2025)**.
- **Relatórios Executivos em 1 Clique**:
  - **HTML Executivo Autossuficiente** (tema dark-slate/emerald, gráficos Chart.js embutidos e tabela pesquisável/filtrável).
  - **PDF Executivo** (`fpdf2`, pronto para diretoria/CFO).
  - **CSV** (UTF-8 com BOM, compatível com Excel PT-BR) e **JSON** completo.
- **Painel Executivo React + TypeScript**:
  - Interface 100% em Português do Brasil com números tabulares, upload arrastar-e-soltar, execução em 1 clique das 4 amostras oficiais, gráficos Recharts (Curva 2026–2033 e Top NCM/NBS), tabela filtrável (`Todos` / `Calculados` / `Inconsistências`) com `memoriaCalculo` expansível e download direto dos relatórios.

---

## Ecossistema Completo — Suíte Receita Federal (4 Repositórios)

Este projeto integra uma suíte open source de 4 repositórios em Português do Brasil construídos sobre os repositórios oficiais da **[Receita Federal do Brasil](https://github.com/ReceitaFederal)**:

| # | Projeto | Repositório GitHub | Página (GitHub Pages) |
| :-: | :--- | :--- | :--- |
| **1** | **API Gateway + SDK Python/TS + CLI** | [receita-federal-calculadora-rtc-api-sdk](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-api-sdk) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-api-sdk/) |
| **2** | **Copiloto Fiscal MCP (IA sem Alucinação)** | [receita-federal-calculadora-rtc-copiloto-mcp](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-copiloto-mcp) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-copiloto-mcp/) |
| **3** | **Auditor Fiscal em Lote & Simulador 2026–2033** *(este repo)* | [receita-federal-calculadora-rtc-auditor-lote](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-auditor-lote) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-auditor-lote/) |
| **4** | **Simulador Web Full-Stack da Reforma Tributária** | [receita-federal-calculadora-rtc-simulador-web](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-simulador-web) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-simulador-web/) |

---

## Cronograma Constitucional Simulado (2026–2033)

| Ano | Fase | CBS | IBS | IS | PIS/COFINS | ICMS/ISS |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **2026** | Ano-Teste (compensável com PIS/COFINS) | 0,90% | 0,10% | 0% | 100% | 100% |
| **2027** | CBS Plena + Entrada IS / Fim PIS-COFINS | 100% (~8,8%) | 0,10% | 100% | **0%** | 100% |
| **2028** | Consolidação CBS Plena + IS | 100% (~8,8%) | 0,10% | 100% | 0% | 100% |
| **2029** | Rampa IBS 10% vs ICMS/ISS 90% | 100% | 10% | 100% | 0% | 90% |
| **2030** | Rampa IBS 20% vs ICMS/ISS 80% | 100% | 20% | 100% | 0% | 80% |
| **2031** | Rampa IBS 30% vs ICMS/ISS 70% | 100% | 30% | 100% | 0% | 70% |
| **2032** | Rampa IBS 40% vs ICMS/ISS 60% | 100% | 40% | 100% | 0% | 60% |
| **2033** | IVA Dual Pleno (Vigência Integral) | **100%** | **100%** | **100%** | **0%** | **0%** |

---

## Estrutura do Repositório

```text
receita-federal-calculadora-rtc-auditor-lote/
├── src/rfb_batch_auditor/
│   ├── parsers/
│   │   ├── xml_parser.py          # NF-e (55), NFC-e (65), NFS-e (91) via lxml + .zip
│   │   └── spreadsheet_parser.py  # CSV (auto-encoding/delimitador) e XLSX (openpyxl)
│   ├── rfb_engine.py              # Motor híbrido auto|live|sandbox (REG-*, VSN-*, memoriaCalculo)
│   ├── transition_model.py        # Curva 2026–2033 + Comparativo Regime Geral vs Simples
│   ├── auditor_service.py         # Processamento concorrente (asyncio.Semaphore), KPIs, JobStore
│   ├── reporters/
│   │   ├── html_report.py         # Relatório HTML único com Chart.js e filtro client-side
│   │   ├── pdf_report.py          # Relatório executivo PDF via fpdf2
│   │   └── csv_exporter.py        # Exportação CSV (UTF-8 BOM) e JSON
│   ├── api.py                     # API REST FastAPI (porta 8010)
│   └── cli.py                     # CLI Typer (`rfb-auditor run` / `serve` / `samples`)
├── samples/
│   ├── lote_operacoes_2027.csv    # 12 itens (6 setores + 2 erros: REG-011 e VSN-001)
│   ├── lote_operacoes_2027.xlsx   # Equivalente Excel gerado via openpyxl
│   ├── nfe_exemplo_55.xml         # NF-e 55 oficial com 4 itens <det>
│   └── nfse_exemplo_91.xml        # NFS-e Nacional 91 (SPED) serviço SaaS
├── frontend/                      # Painel React + Vite + TypeScript + Tailwind + Recharts
├── docs/                          # Landing Page (GitHub Pages: HTML, SVG, SEO, JSON-LD)
├── tests/                         # Suíte Pytest completa (25 testes: parsers, motor, curva, relatórios, API, CLI)
├── .github/workflows/ci.yml       # Integração Contínua (Pytest, Ruff e Build React)
├── Dockerfile.backend
├── Dockerfile.frontend
└── docker-compose.yml             # Stack completa + perfil opcional --profile rfb-official
```

---

## Início Rápido (Desenvolvimento Local)

### 1. Backend Python (`uv` + Python 3.10+)

```powershell
# Criar ambiente virtual e instalar dependências
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -e ".[dev]"

# Executar a suíte de 25 testes automatizados e verificação Ruff
.venv\Scripts\pytest -v
.venv\Scripts\ruff check src tests

# Iniciar a API FastAPI (porta 8010)
.venv\Scripts\rfb-auditor serve --port 8010
```

### 2. Uso via CLI (`rfb-auditor`)

```powershell
# Auditar um arquivo CSV, XLSX, XML, ZIP ou diretório inteiro e gerar HTML + PDF + CSV + JSON
.venv\Scripts\rfb-auditor run samples\lote_operacoes_2027.csv --ano 2027 --out-dir reports --format all

# Listar amostras fiscais disponíveis
.venv\Scripts\rfb-auditor samples
```

### 3. Painel Executivo Frontend (React + Vite + Tailwind)

```powershell
cd frontend
npm install
npm run dev
# Acesse http://localhost:5173 (proxy automático /api -> http://localhost:8010)
```

---

## Endpoints da API REST (`/api`)

| Método | Rota | Descrição |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Status da API, modo RFB (`auto`/`live`/`sandbox`), endpoints e contagem de jobs |
| `GET` | `/api/samples` | Lista as amostras fiscais prontas em `samples/` |
| `POST` | `/api/audit/sample/{name}` | Executa auditoria em lote sobre uma amostra (`?ano=2027&rfb_mode=auto`) |
| `POST` | `/api/audit/upload` | Upload multipart de `.xml`, `.zip`, `.csv` ou `.xlsx` (`file`, `ano`, `regime_padrao`) |
| `GET` | `/api/audit/jobs` | Lista o histórico de auditorias executadas |
| `GET` | `/api/audit/jobs/{id}` | Retorna o resultado completo do job (KPIs, curva 2026–2033, itens, erros) |
| `GET` | `/api/audit/jobs/{id}/report.html` | Relatório Executivo HTML autossuficiente com Chart.js |
| `GET` | `/api/audit/jobs/{id}/report.pdf` | Relatório Executivo PDF (`application/pdf`) |
| `GET` | `/api/audit/jobs/{id}/export.csv` | Exportação CSV (UTF-8 BOM `;`) |
| `GET` | `/api/audit/jobs/{id}/export.json` | Exportação JSON completa do job |

Todas as respostas de auditoria incluem o cabeçalho HTTP `X-RFB-Engine-Mode: live | sandbox`.

---

## Execução com Docker Compose

```bash
# Modo padrão (Backend + Frontend com motor híbrido auto/sandbox)
docker compose up --build

# Modo integrado com as 3 calculadoras oficiais da Receita Federal
RFB_MODE=live docker compose --profile rfb-official up --build
```

- **Painel Web**: `http://localhost:8088`
- **API FastAPI / Swagger**: `http://localhost:8010/docs`

---

## Configuração (`.env`)

Copie `.env.example` para `.env` e ajuste conforme seu ambiente:

- `RFB_MODE`: `auto` (padrão), `live` ou `sandbox`
- `RFB_GATEWAY_URL`: URL opcional da API Gateway unificada (ex.: `http://localhost:8000`)
- `RFB_REGIME_REGULAR_URL`: padrão `http://localhost:8080/api/calculadora`
- `RFB_SIMPLES_NACIONAL_URL`: padrão `http://localhost:8082/api`
- `RFB_DANFSE_URL`: padrão `http://localhost:8081`
- `RFB_MAX_CONCURRENCY`: concorrência máxima do lote via `asyncio.Semaphore` (padrão `12`)

---

## Palavras-chave & Compatibilidade Oficial

Compatível com os contratos e conceitos dos 3 repositórios oficiais publicados pela **[Receita Federal do Brasil](https://github.com/ReceitaFederal)**:

- `calculadora-rtc-regime-regular` (Regime Geral — CBS, IBS UF, IBS Municipal, Imposto Seletivo e `REG-*`)
- `calculadora-rtc-simples-nacional` (Simples Nacional assistido e não-assistido, Anexos I–V, Fator R e `VSN-*`)
- `calculadora-rtc-gerador-danfse` (NFS-e Nacional padrão SPED e DANFSe)

**Termos de referência:** `Receita Federal`, `Calculadora RTC`, `Reforma Tributária`, `EC 132/2023`, `LC 214/2025`, `NT 2026.005`, `CBS`, `IBS`, `Imposto Seletivo`, `Simples Nacional`, `DANFSe`, `NF-e`, `NFC-e`, `NFS-e`, `Auditoria Fiscal em Lote`, `XML`, `CSV`, `Excel`, `FastAPI`, `React`.

---

## Contribuição, Segurança e Licença

- Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para diretrizes de contribuição.
- Consulte [SECURITY.md](SECURITY.md) para reporte responsável de vulnerabilidades.
- Metadados de citação acadêmica/técnica disponíveis em [CITATION.cff](CITATION.cff).
- Distribuído sob licença **MIT** — veja [LICENSE](LICENSE).
