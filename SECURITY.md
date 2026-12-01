# Política de Segurança

## Versões Suportadas

| Versão | Suporte de Segurança |
| :---: | :---: |
| `1.0.x` | Ativo |

## Como Reportar uma Vulnerabilidade

Se você identificar uma vulnerabilidade de segurança neste repositório (por exemplo, falhas em parsing XML/ZIP, XSS em relatórios HTML, exposição de credenciais ou controle de acesso na API), **não abra uma issue pública**.

Envie um relato privado através da aba **Security > Advisories > Report a vulnerability** no GitHub:
`https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-auditor-lote/security/advisories/new`

Inclua, sempre que possível:
- Descrição clara do vetor de ataque e impacto estimado.
- Passos determinísticos para reprodução (ou payload mínimo sanitizado, sem dados fiscais reais de contribuintes).
- Sugestão de mitigação, se disponível.

Nosso objetivo é confirmar o recebimento em até 72 horas e disponibilizar correção coordenada assim que validada.

## Boas Práticas de Operação Segura

- **Documentos Fiscais Reais**: não versione XMLs de NF-e/NFC-e/NFS-e ou planilhas contendo CNPJs, CPFs ou faturamento real de clientes; utilize apenas arquivos sintéticos em `samples/`.
- **Proteção contra XXE e Zip Bomb**: o `xml_parser.py` desabilita entidades externas (`resolve_entities=False`, `no_network=True`) e impõe teto de descompressão de 50 MB para arquivos `.zip`.
- **Credenciais e Gateway**: configure `RFB_GATEWAY_API_KEY` e URLs privadas exclusivamente via `.env` (ignorado no `.gitignore`) ou variáveis de ambiente de produção.
- **CORS**: restrinja `AUDITOR_CORS_ORIGINS` aos domínios autorizados ao publicar a API em ambientes corporativos.
