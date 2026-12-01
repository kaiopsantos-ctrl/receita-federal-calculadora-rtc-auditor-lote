# Como Contribuir — Auditor Fiscal em Lote da Calculadora RTC (Receita Federal)

Agradecemos seu interesse em contribuir para a melhoria da auditoria fiscal em lote e da simulação constitucional da Reforma Tributária Brasileira (EC 132/2023, LC 214/2025 e NT 2026.005).

## Fluxo de Contribuição

1. Faça um *fork* deste repositório (`marlonferreira1800-hue/receita-federal-calculadora-rtc-auditor-lote`).
2. Crie uma branch descritiva a partir de `main`:
   ```bash
   git checkout -b feat/nova-regra-validacao-lc214
   ```
3. Configure o ambiente local de desenvolvimento:
   ```bash
   # Backend Python (Python 3.10+ e uv)
   uv venv .venv
   uv pip install --python .venv/Scripts/python.exe -e ".[dev]"

   # Frontend React + TypeScript
   cd frontend
   npm ci
   ```
4. Implemente sua melhoria com testes automatizados cobrindo o novo comportamento.
5. Valide integralmente antes de abrir o Pull Request:
   ```bash
   # Suíte de testes e linter Python
   .venv/Scripts/pytest -v
   .venv/Scripts/ruff check src tests

   # Verificação de tipos e build do frontend
   cd frontend && npm run build
   ```
6. Abra o Pull Request descrevendo o cenário fiscal (artigo da LC 214/2025, NT 2026.005 ou caso de uso XML/planilha), os resultados dos testes e eventuais impactos nos relatórios.

## Padrões do Projeto

- **Idioma**: documentação, mensagens de erro fiscal (`REG-*`/`VSN-*`), interface web e CLI devem ser mantidos 100% em **Português do Brasil (PT-BR)**.
- **Precisão normativa**: toda alteração em alíquotas, reduções (`cClassTrib`), regras do Imposto Seletivo ou curva 2026–2033 deve referenciar o dispositivo legal correspondente da EC 132/2023, LC 214/2025 ou NT 2026.005.
- **Segurança em parsers**: mantenha `resolve_entities=False` e `no_network=True` no `lxml`, bem como os limites de descompressão de arquivos `.zip` e escape HTML em relatórios.
- **Commits**: utilize mensagens claras no padrão convencional (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`).

## Reporte de Problemas

Para bugs ou sugestões de melhoria, utilize os modelos prontos em `.github/ISSUE_TEMPLATE/`.
