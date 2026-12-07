# Tissify — Base de conhecimento extraída de 12 repositórios

Versão 5 · 07/12/2026 · uso interno (v3: Faturamento, cadastro por convênio e rotina diária do Brasíndice; v4: layout oficial do Brasíndice, vindo do brasindice-robot, seção 15; v5: monitor diário de novidades da ANS, seção 16)

Este é o arquivo para anexar ao projeto. Ele junta tudo o que vale aproveitar de 12 repositórios do GitHub: código, regras, tabelas, processos, textos, ideias e erros a evitar. Foi filtrado pela realidade da Tissify: um serviço (não um software) de faturamento e recurso de glosa para clínicas de imagem e laboratórios do Paraná.

Arquivos que acompanham este documento (pasta `tissify-kb/`):

| Arquivo | O que é |
|---|---|
| `TISSIFY_BASE_CONHECIMENTO.md` | Este documento |
| `tabela38_glosas_consolidada.csv` | 611 códigos de glosa (Tabela 38 da TISS), juntando duas fontes, com categoria e ação sugerida |
| `codigo/tissify_tiss.py` | Código de referência reescrito do zero e testado: leitura segura, dinheiro em centavos, hash, XSD, demonstrativo, checagens e prioridade |
| `skills/` e `*.zip` | 3 skills prontas para instalar no Claude (seção 10) |
| `memoria/` | Memórias no formato do Claude Code (MEMORY.md + 3 arquivos) |
| `codigo/brasindice_diario.py` | Rotina diária do Brasíndice: importa cada edição nova, guarda o histórico, mostra o que mudou e calcula o valor esperado na data do atendimento. Lê o TXT exportado pelo programa Brasíndice e o banco `.GDB` (seções 14 e 15) |
| `codigo/ans_monitor.py` | Monitor diário da ANS: notícias, página do Padrão TISS, consultas públicas, dados abertos e cadastro de operadoras. Classifica o que é relevante e avisa (seção 16) |
| `modelo_cadastro_convenio.csv` | Modelo de cadastro de regras por convênio para imagem e laboratório: 35 campos, cada um com o motivo de existir (seção 13) |

---

## 0. Resumo em 10 linhas

1. **Nenhum dos 12 repositórios é um motor confiável para usar como está.** Quatro são protótipos gerados por IA, com números inventados ou bugs graves. Aproveite ideias e trechos, não os sistemas.
2. **O ativo mais valioso é a Tabela 38 (motivos de glosa).** Juntei duas versões em um CSV de 611 códigos. Ainda assim, **confira contra o pacote oficial da ANS** antes de usar com cliente.
3. **O segundo ativo mais valioso é o hash do epílogo e o XML de recurso de glosa.** Os dois repositórios que calculam o hash **divergem na codificação**. Só um lote aceito por uma operadora real diz qual está certo (seção 4.3).
4. **Nenhum repositório valida o XML contra o XSD oficial, exceto o gerador-de-recurso.** Esse é exatamente o diferencial nº 4 da Tissify. O código está em `tissify_tiss.validar_xsd`.
5. **"Informado menos pago não é glosa."** Antes de falar em perda, confira se a guia está fechada (pago + glosa = informado). O resto é pendência ou guia omissa (seção 5.2).
6. **"Guia omissa" (enviada e não respondida) é a ideia de produto mais forte** que apareceu. Mas ela é cobrança ou reapresentação, não recurso de glosa.
7. **A ANS não recebe o motivo das glosas.** Os dados de motivo por convênio que a Tissify acumular serão inéditos. Isso é argumento de venda e ativo futuro.
8. **Os números de mercado publicáveis são só do estudo glosa-aberta**, que é hospitalar. Não servem para afirmar nada sobre clínica de imagem (seção 7).
9. **Três repositórios não têm licença** (GlosaZero, gerador-de-recurso, assistente). Reimplemente as ideias; não copie o código.
10. **Prazo de recurso é contratual, por operadora.** Nenhum repositório tem esse dado de verdade. Monte a planilha de prazos por convênio do Paraná.

---

## 1. Mapa dos 12 repositórios

| Repositório | O que é de fato | Maturidade | Licença | Valor para a Tissify |
|---|---|---|---|---|
| **gerador-de-recurso-de-glosa-ans** | App desktop (Tkinter) que lê o XML SP-SADT enviado e gera o XML `RECURSO_GLOSA` com hash e validação XSD | Funcional, 1 arquivo, sem testes | **Nenhuma** | **Alto**: estrutura do XML de recurso, hash, XSD |
| **Glosas-XML-para-Excel** | App desktop (PyQt5) que transforma o XML de retorno em Excel de glosas | Funcional e simples, já usado de verdade | GPL-3 | **Alto**: tabela de 603 códigos e nomes de tag reais do demonstrativo |
| **assistente-glosas-tiss** ("Tissê") | Chatbot Streamlit + Gemini com RAG sobre as tabelas TISS (trabalho de curso da DIO) | Funcional, educacional | Nenhuma ("fins educacionais") | **Alto**: 527 códigos com categoria e ação, prompts anti-alucinação, texto do processo de recurso |
| **glosa-aberta** | Estudo estatístico dos dados abertos do TISS hospitalar 2025 (8 milhões de internações) | Rigoroso, 11 testes passando, revisão adversarial | MIT + CC BY 4.0 | **Alto**: conceitos de conciliação, números citáveis com fonte, método de credibilidade |
| **GlosaZero** | SaaS (FastAPI + Next.js) que cruza envio × retorno, gera fila e XML de recurso | Protótipo gerado por IA em uma tacada; bugs graves | **Nenhuma** | **Médio**: modelo de conciliação, KPIs, modelos de justificativa. Motor não confiável |
| **auditaglosa** | Next.js que lê um CSV de glosas e vende o "ofício de recurso" via Stripe | Protótipo; 7 de 8 códigos de glosa errados; paywall burlável | Nenhuma | **Baixo**: só a ideia de "valor recuperável" e o alerta do que não fazer |
| **ValidadorDeTISS** | Flask + OCR (Tesseract) que "valida" foto de guia contra um manual em PDF | Brinquedo: regras genéricas por regex | Nenhuma | **Baixo**: só o manual de preenchimento da Unimed Sobral (2014, TISS 3.02) como exemplo de checklist por operadora |
| **Faturamento** | Script de terminal (Python, ~200 linhas) para cadastrar as regras contratuais de cada convênio em JSON | Exercício de iniciante; sem testes | Nenhuma | **Médio pela ideia**: cadastro de regras por convênio. Código descartável |
| **LoadCenter_LC-download-site** | Só o site de venda do Load Center (programa Windows pago que baixa edições do portal Brasíndice com login automático) | O código do robô não está no repositório | Proprietária: proíbe engenharia reversa e redistribuição | **Só a ideia**: login com sessão, download por edição, uma pasta por edição |
| **brasindice-robot** | Robô Java (2020–2021, Tiago Daniel Teixeira) que baixa o instalador do Brasíndice no portal, instala, exporta os TXT pelo próprio programa e lê o banco Firebird | Funcional na época; automação de teclado e mouse frágil; URLs de 2020 | MIT | **Alto pelo conhecimento**: layout real do TXT exportado, tabelas do banco (preço por alíquota de ICMS, novos, excluídos) e fluxo do portal. Reimplementado na seção 15 |
| **ans-app** | App de BI (FastAPI + Vue) sobre as demonstrações contábeis das operadoras e o cadastro CADOP. Nasceu do teste técnico de raspagem da ANS (Anexos I e II do Rol) | Funcional, 127 testes; raspagem frágil (URLs fixas, `verify=False`, filtro de "Anexo I" que também pega o "Anexo II") | **Nenhuma** | **Médio**: fontes de dados abertos, CADOP com registro em 6 dígitos, lição do decimal com vírgula, agendamento e webhook. Reimplementado na seção 16 |
| **receita-federal-calculadora-rtc-auditor-lote** | Auditoria tributária (CBS/IBS) de NF-e e NFS-e em lote | Organizado, 25 testes; motor fiscal com alíquotas fixas | MIT | **Médio** como arquitetura: formato do apontamento, agrupamento, relatórios |

Autores: os 8 repositórios de faturamento e glosa são forks de terceiros (Peter Pedro, Rapha Bott, Mateus Fantazzini, Davi Ribeiro, Ismael Brito, Leandro César/Syneri, João Eduardo Sens/Sens Labs e outros). **Syneri e Sens Labs são possíveis concorrentes** da área de saúde e IA.

---

## 2. Princípios que saem desta análise (para o sistema e para a operação)

1. **Toda regra precisa de fonte.** Código de glosa → Tabela 38 oficial. Prazo → contrato da operadora. Número de mercado → estudo citado. Os repositórios que erraram (auditaglosa, GlosaZero) escreveram códigos "de memória".
2. **Dinheiro sempre em centavos (inteiro).** Nunca em float. (GlosaZero acertou nisso; o gerador-de-recurso usa `float`.)
3. **Nunca invente valor padrão quando o dado falta.** O auditaglosa preenche valor vazio com R$ 150 e glosa vazia com 1001. Na Tissify, um dado faltante gera pendência para conferência humana.
4. **Validar no XSD da ANS antes de qualquer envio.** Hash e schema são os motivos clássicos de rejeição do arquivo inteiro.
5. **Conciliar item a item, em vários demonstrativos.** A operadora paga o mesmo lote em mais de um retorno. Só marque guia omissa depois de um prazo de tolerância.
6. **Correção só com aprovação da clínica.** O "espelho de recurso" em PDF (ideia do GlosaZero) é o documento de aprovação.
7. **Separar Fato, Inferência e Hipótese** em todo relatório ao cliente (método do glosa-aberta).
8. **Não guardar o que não precisa.** Para conciliar bastam número da guia, senha, procedimento e valores. Nome e carteira do beneficiário ficam fora da base da Tissify sempre que possível (LGPD, art. 5º II: dado de saúde é sensível; RN ANS 501/2022, art. 21).

---

## 3. Tabela 38 — motivos de glosa

### 3.1 O que foi consolidado

`tabela38_glosas_consolidada.csv`, com as colunas:
- `codigo`, `descricao`;
- `descricao_alternativa`, quando as fontes divergem;
- `categoria`;
- `observacao_acao`, o que verificar;
- `fonte`.

| Situação | Códigos |
|---|---|
| Iguais nas duas fontes | 492 |
| Divergentes (quase todos só acento ou pontuação) | 28 |
| Só no Glosas-XML-para-Excel (31xx e 50xx) | 84 |
| Só no assistente-glosas-tiss | 7 (1909, 2424, 2701, 2709, 2906, 3005, 3006) |
| **Total** | **611** |

Divergências de conteúdo, não só de acento:
- 1835/1836: "Analgesia" × "Analogia" por dia subsequente;
- 3016: "na mesma especialidade" × "pelo mesmo profissional, na mesma especialidade";
- 5016;
- 2211: "pacote negociado" × "pacote".

Faixas por prefixo:

| Prefixo | Assunto |
|---|---|
| 10–11 | Beneficiário e protocolo |
| 12 | Prestador |
| 13 | Guia |
| 14 | Autorização |
| 15–16 | Clínico |
| 17 | Financeiro |
| 18 | Procedimento |
| 19 | Internação |
| 20 | Material |
| 21 | Medicamento |
| 22 | OPME |
| 23 | Gases |
| 24 | Taxas |
| 25 | Série |
| 26 | Honorário |
| 27 | Exame |
| 28 | Pacote |
| 29 | Recurso de glosa |
| 30–31 | Odontologia (31xx sem categoria confirmada) |
| 50 | Técnico/TISS |

**Para imagem e laboratório, as faixas que mais importam:** 10 (beneficiário), 13 (guia), 14 (autorização e senha), 17 (financeiro e valor), 18 (procedimento), 20/21 (contraste e material) e 27 (exame).

### 3.2 O que NÃO usar

- **auditaglosa** (`lib/tiss-engine.ts`): 7 de 8 códigos estão errados. Exemplos:
  - 1006 é "Atendimento após o desligamento do beneficiário", não "guia sem assinatura";
  - 1801 é "Procedimento inválido";
  - 2501 é "Procedimento em série inválido", não carência.
- **GlosaZero** (`table38_rules.py`): 22 códigos escritos de memória. Carência é 1007, não 1012. 9901 e 9902 são códigos internos inventados, e mandá-los para a operadora faz o recurso ser recusado.
- A classificação "reversível / não reversível" desses dois repositórios é opinião, não dado.

### 3.3 Próximo passo obrigatório

Baixe o pacote TISS vigente no portal da ANS (Padrão TISS > Componente de Representação de Conceitos em Saúde > Tabela 38) e compare com o CSV. O pacote vem em Excel; a comparação é a mesma que fiz entre as duas fontes. Só depois use as descrições em texto de recurso.

---

## 4. Técnica TISS: XML, hash, schema e recurso

### 4.1 Ler XML com segurança e tolerância (código: `tissify_tiss.py`)

- **Bloquear DTD e entidades (XXE)**: `resolve_entities=False, no_network=True`. Ideia vinda do auditor-lote e do GlosaZero (`defusedxml`).
- **Ignorar o prefixo de namespace.** Cada sistema grava `ans:`, `tiss:`, `ns2:` ou nenhum. Use o nome local da tag (`local()`).
- **Tentar várias codificações.** Sistemas antigos declaram UTF-8 e gravam Latin-1. Ordem: declarada → utf-8 → iso-8859-1 → windows-1252.
- **Detectar a versão** pela tag `Padrao` (4.x) ou `versaoPadrao` (3.x).
- **Detectar arquivo trocado** (ideia do GlosaZero): olhe os primeiros 8 KB. `loteGuias` é envio; `demonstrativoAnaliseConta` é retorno. Avise antes de processar.
- **Detectar reimportação** pelo SHA-256 do arquivo.

### 4.2 Estrutura do demonstrativo de retorno

A estrutura que o **Glosas-XML-para-Excel** usa contra XML reais é a referência:

```
demonstrativoAnaliseConta
 └ dadosConta / dadosProtocolo (numeroLotePrestador, numeroProtocolo)
    └ relacaoGuias (numeroGuiaPrestador, numeroGuiaOperadora, senha,
       │            valorInformadoGuia, valorLiberadoGuia, valorGlosaGuia,
       │            motivoGlosaGuia/codigoGlosa  ← glosa da guia inteira)
       └ detalhesGuia (dataRealizacao, procedimento/codigoTabela, codigoProcedimento,
                      valorInformado, valorLiberado,
                      relacaoGlosa/valorGlosa + tipoGlosa  ← glosa do item)
```

- **Glosa pode vir na guia** (`motivoGlosaGuia`) **ou no item** (`relacaoGlosa`). Leia as duas.
- O **GlosaZero procura `dadosGuia`/`guiaAnalisada`**, provavelmente nomes errados. O XML real devolveria zero guias e marcaria o lote inteiro como omisso.
- **Bug no Glosas-XML-para-Excel** (`parseXML.py`, cálculo do relatório por guia): usa `dfProcedimentos` no lugar de `dfGuias`.
- **Confirme as tags no XSD** da versão de cada operadora.

### 4.3 Hash do epílogo — atenção à divergência

A regra é o MD5 da concatenação dos textos de todas as tags folha, na ordem do documento, sem o `epilogo`. Os dois repositórios implementam de formas diferentes:

| | gerador-de-recurso | GlosaZero |
|---|---|---|
| Espaços | mantém o texto como está | apara (`strip`) cada texto |
| Codificação antes do MD5 | UTF-8 | ISO-8859-1 (depois de sanear) |

Com texto só ASCII, os dois dão o mesmo hash. **Com acento** ("abdômen", "Conceição"), dão hashes diferentes. Verifiquei isso no teste.

**Como resolver:** pegue um XML que uma operadora do Paraná **aceitou** e rode `conferir_hash()`. A função calcula as duas variantes e diz qual confere. Grave a resposta por operadora.

Também vale: `sanear_latin1()` troca travessão, aspas curvas e reticências antes de gravar. Justificativa colada do Word quebra o ISO-8859-1.

### 4.4 Validação no XSD oficial

- `validar_xsd(root, pasta_schemas)` procura `tissV4_01_00.xsd` (ou a versão do arquivo) na pasta do pacote da ANS e devolve os erros com o número da linha.
- O pacote tem vários XSD que se importam: mantenha todos juntos.
- O gerador-de-recurso aceita até o `.zip` do pacote e extrai sozinho, uma boa ideia de usabilidade.

### 4.5 XML de recurso de glosa (`RECURSO_GLOSA`)

Ordem dos elementos (`ctm_recursoGlosa`, segundo o gerador-de-recurso; confirme no XSD):

```
mensagemTISS
 cabecalho
   identificacaoTransacao: tipoTransacao=RECURSO_GLOSA, sequencialTransacao,
                           dataRegistroTransacao, horaRegistroTransacao
   origem/identificacaoPrestador/codigoPrestadorNaOperadora
   destino/registroANS
   Padrao
 prestadorParaOperadora/recursoGlosa/guiaRecursoGlosa
   registroANS, numeroGuiaRecGlosaPrestador, nomeOperadora (máx. 70),
   objetoRecurso (1=protocolo, 2=guia), dadosContratado/codigoPrestadorNaOperadora,
   numeroLote, numeroProtocolo,
   opcaoRecurso/recursoGuia (numeroGuiaOrigem, senha,
     opcaoRecursoGuia/itensGuia: sequencialItem, dataInicio,
       procRecurso (codigoTabela, codigoProcedimento, descricaoProcedimento),
       codGlosaItem, valorRecursado, justificativaItem)
   valorTotalRecursado, dataRecurso
 epilogo/hash
```

Regras de negócio que funcionam:
- **um arquivo por par (lote, protocolo)**;
- sequencial de transação incremental;
- protocolo e lote obrigatórios por guia;
- configuração por guia (código e justificativa), com padrão aplicável em lote.

Erros a não repetir:

| Erro | Onde aparece | Correção |
|---|---|---|
| `valorRecursado` = valor total do item | gerador-de-recurso | Deve ser o **valor glosado** |
| Um código de glosa por guia | gerador-de-recurso | O código é **por item** |
| `codigoPrestadorNaOperadora` recebe o CNES | GlosaZero | São campos diferentes |
| `numeroGuia*` recebe o número do lote | GlosaZero | Usar o número da guia |
| `codigoTabela` sempre 22 | GlosaZero | Material e medicamento usam 19 e 20 |
| Recurso com código 9901 para guia omissa | GlosaZero | Código inexistente; guia omissa não é glosa |
| Ignora `outrasDespesas` | GlosaZero | **Contraste e material**, onde está boa parte das glosas de imagem |

Outros pontos:
- **A justificativa tem limite de 500 caracteres** (Componente Organizacional TISS, segundo o assistente). Escreva curto e objetivo.
- **Recursos com protocolo** (fluxo TISS):
  - Prestador → Operadora: `RecursoGlosa`;
  - Operadora → Prestador: `RecebimentoRecursoGlosa` (protocolo);
  - Operadora → Prestador: `RespostaRecursoGlosa`;
  - Prestador → Operadora: `SolicitacaoStatusRecursoGlosa`.

---

## 5. Conciliação: envio × retorno (o miolo do serviço)

### 5.1 Três tipos de perda (modelo do GlosaZero, corrigido)

| Tipo | Como detectar | O que fazer |
|---|---|---|
| **Glosa explícita** | Item ou guia com código da Tabela 38 | Recurso (se procedente) ou correção de processo |
| **Guia omissa** | Guia enviada que não aparece em **nenhum** demonstrativo depois do prazo de tolerância | Cobrança, questionamento do protocolo ou reapresentação. **Não é recurso de glosa** |
| **Subpagamento silencioso** | Sem código de glosa, mas pago < quantidade × valor contratado (tolerância de 2 centavos) | Recurso por valor ou cobrança; exige a tabela contratada **com vigência** |

Correções obrigatórias em relação ao GlosaZero:
- acompanhar cada guia em **vários demonstrativos** (o segundo retorno de um lote gerou 24 omissas falsas no teste do agente);
- casar item por (guia, sequencial, procedimento), **nunca** "pegar o primeiro item livre";
- tratar reapresentação: a mesma guia pode voltar em outro lote;
- incluir `outrasDespesas`;
- a tabela contratada precisa de data de início e fim de vigência.

### 5.2 Guia fechada e cascata do resíduo (do glosa-aberta, com base na ficha do PDA 057 da ANS)

- **Guia fechada**: `pago + glosa ≥ informado − R$ 1`. Só nela faz sentido falar em taxa de glosa.
- **"Informado − pago não é glosa."** No estudo hospitalar, a glosa explicava só 29% dessa diferença.
- Cascata para explicar ao cliente onde está a diferença (cada guia cai na primeira regra que bater):

| Ordem | Regra |
|---|---|
| 1 | Pago = 0 e glosa = 0 (sem retorno ainda) |
| 2 | Valor preestabelecido em contrato |
| 3 | Pacote |
| 4 | Fornecimento direto pela operadora |
| 5 | Pago > informado |
| 6 | Restante |

### 5.3 Checagens de sanidade (`checagens_sanidade()`)

- informado ≤ 0;
- pago negativo;
- glosa > informado;
- pago > informado (ou > 2× informado);
- pago + glosa > informado + R$ 1;
- **erro de escala ×1000**: informado ÷ pago entre 999 e 1001. Exemplo real: 69180 informado × 69,18 pago, vírgula perdida. O estudo achou mais de 84 mil itens assim. Vale checar também ×10 e ×100 **antes do envio**;
- todos os itens múltiplos de 10 (valor sem centavos, sinal de digitação).

### 5.4 Fila de recurso e prazos

- **Prazo fatal** = data do demonstrativo + prazo contratual da operadora (dias corridos, salvo contrato).
- **Prioridade** = centavos glosados ÷ dias restantes. Prazo vencido sai da fila e vai para análise.
- **Faixas**:

  | Faixa | Dias restantes |
  |---|---|
  | Crítico | ≤ 5 |
  | Atenção | ≤ 15 |
  | No prazo | acima de 15 |
  | Prescrito | prazo vencido |

- **Glosa pequena vale menos esforço.** No estudo hospitalar, 27% das contas glosadas perdem menos de 1% e somam 0,3% do valor glosado. Ordene pela curva ABC de valor glosado (A até 80%, B até 95%).
- Regras do lote de recurso:
  - uma operadora por lote;
  - só itens em aberto;
  - item vencido exige confirmação explícita;
  - estados: aberto → em recurso → recuperado ou mantido.
- **Prazo de recurso: não há fonte única.**
  - O código 2907 da Tabela 38 diz "Prazo de 180 dias ultrapassado para solicitação de reanálise". É a descrição de um motivo de glosa, não uma regra geral.
  - O prazo real está no **contrato** (Lei 13.003/2014; RN ANS 503/2022 trata da contratualização).
  - **Tarefa:** planilha de prazos por convênio do Paraná, com a cláusula citada.

### 5.5 Modelo de dados mínimo (do GlosaZero, completado)

| Entidade | Campos principais |
|---|---|
| `Operadora` | registro ANS, nome, prazo de recurso (dias), variante de hash que confere, versão TISS |
| `TabelaContratada` | operadora, código TUSS, tabela (18/19/20/22), valor em centavos, **vigência início/fim** |
| `LoteEnvio` | número, operadora, versão, sha256, data de envio, protocolo |
| `Guia` | número prestador/operadora, senha, data, tipo, status de conciliação, lote |
| `Item` | sequencial, tabela, código, quantidade, unitário, total, **outras despesas** |
| `Retorno` | protocolo, data do demonstrativo, sha256 (vários por lote) |
| `Glosa` | item ou guia, código Tabela 38, valor, status, prazo fatal, justificativa, **aprovação da clínica (quem, quando)** |
| `LoteRecurso` | operadora, lote, protocolo, hash, status (gerado, enviado, respondido) |

Chave de idempotência da glosa: (guia, item, código). Se um item tem mais de um motivo, conteste pelo principal e cite os outros na justificativa.

---

## 6. Recurso de glosa: processo e textos

### 6.1 Processo (do assistente-glosas-tiss, ajustado)

**Antes de recorrer:**
1. Identificar o código e ler a descrição oficial.
2. Verificar a categoria.
3. Conferir o contrato (prazo e regra).
4. Reunir as evidências: pedido médico, laudo, senha, guia assinada, folha de sala.

**Ao montar:**
- citar o código;
- uma justificativa objetiva (até 500 caracteres);
- anexar o documento que prova o ponto;
- respeitar o prazo.

**Depois de enviar:**
- registrar o protocolo;
- consultar o status;
- se a glosa for mantida (código 2902), decidir entre novo recurso e baixa definitiva.

**Glosas do próprio recurso** (faixa 29): 2901 revisão inválida, 2903 sem justificativa, 2904 recurso duplicado, 2906 número de guia inválido, 2907/2909 prazo. Todas evitáveis com o checklist.

### 6.2 Modelos de justificativa (reescritos em tom Tissify; mapear para o código oficial antes de usar)

Use as variáveis `{guia}`, `{senha}`, `{tuss}`, `{data}`, `{lote}`, `{protocolo}`, `{valor_glosado}`, `{valor_contratado}`, `{valor_pago}`. Nenhum texto deve citar lei ou súmula sem número verificado.

| Situação (para imagem e laboratório) | Texto-base | Anexo |
|---|---|---|
| Senha ou autorização questionada | "Procedimento {tuss} da guia {guia}, realizado em {data}, autorizado previamente pela operadora sob a senha {senha}, informada no lote {lote}. Solicitamos a revisão e o pagamento de {valor_glosado}." | Espelho da autorização |
| Elegibilidade do beneficiário | "A operadora emitiu a senha {senha} para este atendimento, o que confirma a elegibilidade na data {data}. Solicitamos a revisão da glosa da guia {guia}." | Espelho da autorização |
| Duplicidade (exame bilateral, regiões diferentes, mais de uma sessão) | "Não há duplicidade: são execuções distintas do procedimento {tuss} (lados ou regiões anatômicas diferentes), registradas sob a senha {senha}." | Laudo indicando lados ou regiões |
| Valor abaixo do contratado | "O valor cobrado segue a tabela contratada vigente em {data} ({valor_contratado}). Foi liberado {valor_pago}. Solicitamos o complemento de {valor_glosado}." | Página da tabela ou cláusula |
| Laudo ou resultado não recebido | "Segue o laudo assinado pelo médico responsável, referente à senha {senha}." | Laudo |
| Pedido médico ausente ou ilegível | "Segue cópia legível do pedido médico, assinado e carimbado pelo solicitante." | Pedido |
| Assinatura ausente | "Segue cópia da guia assinada pelo beneficiário e pelo executante." | Guia digitalizada |
| Material ou contraste "incluso" | "O item {tuss} não faz parte de taxa ou pacote contratado e tem uso registrado no atendimento." | Registro de uso e cláusula |
| Envio fora do prazo | "O lote {lote} foi transmitido em {data}, dentro do prazo contratual." | Protocolo de envio |

**Não usar:**
- "minuta de notificação extrajudicial" (GlosaZero), que tem tom agressivo e citações erradas (RN 503 rotulada como TISS; NIP, que é canal do beneficiário);
- ofício do auditaglosa, que cita RN 305 (substituída pela RN 501/2022) e afirma "elegibilidade confirmada e cobertura contratual" para todas as guias sem verificar.

### 6.3 Espelho de recurso para aprovação da clínica

Um PDF por lote de recurso (ideia do GlosaZero) com:
- dados da clínica e da operadora;
- tabela guia a guia (código, valor, justificativa, anexo);
- total;
- campo "aprovado por / data".

É o documento que materializa a promessa "nenhuma correção sem aprovação da clínica". Faça com fpdf2 (licença LGPL, leve).

---

## 7. Números de mercado que podem ser citados (e como)

Todos vêm do **glosa-aberta**, com fonte nos dados abertos TISS da ANS 2025. São **internações hospitalares**, não clínica de imagem. O próprio estudo diz: "Nenhuma conclusão deste estudo vale para o TISS ambulatorial". Use para contexto, nunca como promessa.

| Indicador | Valor | Forma correta de citar |
|---|---|---|
| Internações com alguma glosa (Brasil) | 42,1% | "Em 2025, 42% das internações pagas pelos planos tiveram alguma glosa (dados abertos ANS, estudo glosa-aberta)" |
| Internações com glosa no **Paraná** | 48,5% (460.661 internações) | Idem, recorte PR |
| Taxa de glosa em valor | 6,6% a 7,2% (com corte de extremos) | Nunca citar 12,4% ou 77,1% (inflados por erro de escala) |
| Cooperativas médicas (Unimeds) | 42,7% em número, 4,9% em valor | Contexto do PR |
| Glosa inicial × final (PDA 057, mediana) | 2,6% × 2,5% (1º semestre de 2025) | Sugere pouca reversão em recurso (inferência) |

Não usar:
- "5% a 12% do faturamento" (GlosaZero, sem fonte);
- "média aceitável ANS até 5%" (auditaglosa, inventado);
- projeções do simulador do GlosaZero (dados fixos no código).

**Frase com fonte oficial para marketing:** "A ANS não recebe o motivo das glosas" (ficha técnica do PDA 057). Quem sabe por que a clínica é glosada é quem confere guia por guia.

---

## 8. Ideias de produto e marketing (priorizadas)

**Fazer já (operação):**
1. **Diagnóstico de faturamento** (a chamada para ação atual): ler os XML de retorno dos últimos meses e entregar:
   - top motivos em R$ por convênio;
   - guias não fechadas;
   - guias omissas;
   - erros de escala;
   - fila de recurso por prazo.

   Tudo com dados que a clínica já tem e sem gravar nome de paciente.
2. **Checklist pré-envio por convênio**: carteira válida na data, senha presente e dentro da validade (código 1405), CBO e conselho, código TUSS da tabela contratada, contraste e material na guia certa, escala de valor, hash, XSD.
3. **Planilha de prazos e regras por convênio do PR**, com a cláusula citada. Os manuais de preenchimento de cada operadora (como o da Unimed Sobral no ValidadorDeTISS, que é de 2014) viram itens do checklist. Busque os vigentes das Unimeds do PR e das demais operadoras.
4. **Relatório mensal por convênio** (KPIs do GlosaZero):
   - % de glosa;
   - R$ retido (aberto + em recurso);
   - R$ recuperado;
   - prazo médio de processamento;
   - guias omissas;
   - top 5 motivos;
   - "R$ que vencem em 7 dias".

**Fazer depois (ativo e marketing):**

5. **Raio-X público das operadoras do PR** com o PDA 057 da ANS. Ele traz por operadora:
   - % de glosa inicial e final;
   - **tempo médio de pagamento**;
   - **guias sem retorno**.

   O glosa-aberta baixou, mas não analisou, as duas últimas. É conteúdo de prospecção com fonte oficial. Cuidado ao nomear operadoras.
6. **Estudo aberto "glosa ambulatorial no Paraná"** (SP/SADT, imagem e laboratório): a lacuna que o glosa-aberta deixou. Primeiro confirme se o TISS ambulatorial aberto traz campo de glosa. Mesmo método: código aberto, limites explícitos, DOI.
7. **Assistente interno de consulta TISS** no modelo do Tissê:
   - RAG sobre a Tabela 38, TUSS e manuais;
   - modo local quando a IA falha;
   - "não sei" quando a informação não está na base.

   É ferramenta da equipe, não argumento de venda.

**Não fazer:**
- vender software com paywall;
- simulador com números fixos;
- prometer "glosa zero" ou porcentagem de recuperação;
- OCR de foto de guia (ValidadorDeTISS): o XML já tem os dados estruturados.

---

## 9. Riscos e cuidados

| Risco | Onde | Cuidado |
|---|---|---|
| Copiar código sem licença | GlosaZero, gerador-de-recurso, assistente, auditaglosa, ValidadorDeTISS | Reimplementar (como em `tissify_tiss.py`) ou pedir autorização |
| GPL-3 contamina o código | Glosas-XML-para-Excel | A tabela de códigos é dado público da ANS (pode usar); o código, não copie para software fechado |
| Dados de paciente | Todos guardam nome e carteira em texto puro | Não gravar; se precisar, cifrar e definir prazo de retenção; termo de confidencialidade com a clínica |
| Paywall burlável | auditaglosa (`?paid=true`), GlosaZero (`demo-confirm-payment`) | Irrelevante para a Tissify (serviço), mas mostra o nível desses protótipos |
| Números sem fonte | GlosaZero, auditaglosa, README do auditor-lote | Regra de prova da Tissify: `[PROVA PENDENTE]` |
| Versão do TISS | Repositórios misturam 3.02, 3.05, 4.01 e 4.03 | Registrar a versão por operadora e validar no XSD correspondente |
| Dados abertos em manutenção | glosa-aberta | Os números de 2025 podem mudar se a ANS republicar |

---

## 10. Skills prontas

Na pasta `skills/` estão 3 skills no formato do Claude (`SKILL.md`). Para usar:
- **no Claude.ai:** Configurações > Capacidades > Skills > enviar a pasta zipada;
- **no Claude Code:** copiar para `~/.claude/skills/`.

| Skill | Para que serve |
|---|---|
| `tissify-tiss-tecnico` | Ler, conferir e gerar XML TISS: demonstrativo, hash, XSD, recurso, checagens de valor |
| `tissify-recurso-glosa` | Decidir se cabe recurso, escrever a justificativa no tom Tissify e montar o espelho para aprovação |
| `tissify-diagnostico-faturamento` | Montar o diagnóstico de faturamento e o relatório mensal da clínica |

Elas funcionam junto com as skills que você já tem (`tissify-copy` e `tissify-identidade-visual`).

---

## 11. Do auditor-lote (Receita Federal) — o que ficou da primeira análise

- **Formato do apontamento**: `codigo, severidade, campo, mensagem, remediacao, fundamentacao`. Use para cada item do checklist; `fundamentacao` = código da Tabela 38 ou cláusula do convênio.
- **Agrupamento por código** com contagem, guias afetadas e ordenação por severidade e ocorrência: é o formato do diagnóstico.
- **Memória de cálculo por item**: trilha do que foi conferido e corrigido.
- **Leitura de CSV/XLSX** com detecção de codificação e separador, para relatórios exportados do sistema da clínica.
- **Relatórios HTML (arquivo único), PDF e CSV com BOM** (abre certo no Excel brasileiro).
- Descartar o motor tributário e o painel React.
- Tema de conteúdo possível: a reforma tributária muda a NFS-e das clínicas. Fora do posicionamento; só citar a LC 214/2025 diretamente.

---

## 12. Lista de tarefas que esta análise gera

1. [ ] Baixar o pacote TISS vigente da ANS (XSD + Tabela 38) e comparar com `tabela38_glosas_consolidada.csv`.
2. [ ] Rodar `conferir_hash()` em um lote **aceito** de cada operadora do PR e anotar a variante.
3. [ ] Rodar `ler_demonstrativo()` em um XML de retorno real da ND/Artro (localmente, sem subir dado de paciente) e corrigir as tags que não baterem.
4. [ ] Preencher `modelo_cadastro_convenio.csv` para cada convênio da ND/Artro, com a cláusula de cada regra (seção 13).
5. [ ] Montar o checklist pré-envio por convênio (seção 8, item 2).
6. [ ] Definir o modelo do diagnóstico de faturamento com os blocos da seção 8, item 1.
7. [ ] Brasíndice: confirmar no contrato da assinatura se o download automatizado e o uso para conferir guias de clientes são permitidos; depois rodar `brasindice_diario.py inspecionar` na primeira edição real (seções 14 e 15).
9. [ ] Brasíndice: descobrir como a assinatura entrega a tabela hoje (TXT exportado pelo programa, banco `.GDB` ou outro formato) e qual alíquota de ICMS vale para o PR (`BRAESTADOS`); conferir com o contador (seção 15).
10. [ ] Monitor ANS: rodar `ans_monitor.py testar-fontes` num computador com acesso ao gov.br, corrigir as URLs que falharem, preencher `operadoras_clientes` com o registro ANS de cada convênio da ND/Artro e agendar (seção 16).
8. [ ] Avaliar o Raio-X do PDA 057 para o PR como conteúdo de prospecção.

---

## 13. Repositório Faturamento — cadastro de regras por convênio

**O que é.** É um script de terminal (`Codigo.py`, cerca de 200 linhas, autor Davi Ribeiro, Ismael Brito, 11/2026, sem licença). Ele cadastra, consulta e altera, por convênio:
- a tabela de honorários;
- as tabelas de medicamentos e de materiais;
- limites diários de fisioterapia e fonoaudiologia.

Os dados ficam num arquivo JSON. O foco é hospitalar (UTI, andares).

**O que aproveitar: só a ideia.** A ideia é central para a Tissify: **as regras de cobrança de cada convênio precisam estar escritas num cadastro, não na cabeça de quem fatura.** Isso responde ao diferencial "não depende de uma pessoa só da clínica" e alimenta o checklist pré-envio, o valor esperado (subpagamento) e o prazo de recurso.

**O que não aproveitar: o código.**

| Problema | Consequência |
|---|---|
| A opção 6 grava na chave `fonoaudiologia` (minúscula) em vez de `Fonoaudiologia` (`Codigo.py:202`) | A alteração nunca aparece |
| Validação ao contrário: avisa "você digitou um número" em campos de quantidade e grava assim mesmo | Dado inválido entra no cadastro |
| Ao alterar, o valor antigo é apagado: sem histórico, sem vigência | Impossível saber qual regra valia na data do atendimento |
| Sem fonte (cláusula ou aditivo) para cada regra | Não sustenta recurso |
| Tudo em texto livre | Não dá para calcular valor esperado |
| Aspas dentro de f-string | Só roda em Python 3.12 ou mais novo |

**O que foi feito com a ideia:** `modelo_cadastro_convenio.csv`, com 35 campos para clínica de imagem e laboratório, em 6 blocos:

| Bloco | O que registra |
|---|---|
| Identificação | registro ANS, código do prestador na operadora (não é o CNES), portal |
| Versão | versão TISS e variante de hash que a operadora aceita |
| Prazos | envio, recurso (a partir de quando, dias corridos ou úteis), pagamento, tolerância para guia omissa |
| Tabelas | procedimentos (CBHPM, edição e ajuste, filme/UCO), materiais e medicamentos (Simpro/Brasíndice e ajuste), arquivo da tabela contratada |
| Regras | exames que exigem autorização, validade da senha, como cobrar contraste, exames bilaterais, pedido e laudo exigidos, assinatura, limites de quantidade, pacotes |
| Recurso e fonte | formato do recurso, objeto, anexos aceitos; **cláusula de origem, vigência início/fim, quem atualizou e quando** |

Regras para usar o modelo:
- **Toda linha tem fonte.** Sem cláusula, o campo fica `[PENDENTE: confirmar com a operadora]`.
- **Nunca sobrescreva: feche a vigência** e crie uma linha nova. O valor certo é o vigente **na data do atendimento**.
- Comece pelos convênios que mais pesam em valor na ND e na Artro.
- O modelo também é argumento de venda: "suas regras de convênio ficam documentadas e não saem da clínica junto com a faturista".

---

## 14. Brasíndice atualizado todo dia (repositório LoadCenter + `brasindice_diario.py`)

**Premissa corrigida.** O Brasíndice não muda todo dia: sai por **edição**, cada uma com número e data. Uma rotina diária serve para:
- verificar todo dia se chegou edição nova;
- importar sem demora quando chegar;
- avisar quando passar tempo demais sem edição nova.

O que importa para conferir guia é o **preço vigente na data do atendimento**, não o "de hoje".

**O repositório LoadCenter.** Tem só o site de venda (HTML) e um agendamento que mantém o banco do site ativo. O programa (Windows, Edge, Selenium, R$ 49,90/mês) é de terceiro, com licença que proíbe engenharia reversa e redistribuição. Nada dele foi copiado. Foi aproveitada só a ideia: login automático com sessão temporária, download por número de edição e uma pasta por edição.

**O que o `brasindice_diario.py` faz** (testado com duas edições fictícias, arquivo em CP1252 e números no formato brasileiro):

| Função | Detalhe |
|---|---|
| Fonte "pasta" (padrão) | Importa o que cair na pasta de entrada (CSV, TXT, XLSX ou ZIP). O nome precisa ter a data (`PMC_01122026.txt` ou `ed1247_2026-12-01.csv`). No layout de exportação o número da edição vem do próprio arquivo. Arquivo com erro fica na entrada, e a rotina sai com código 1 |
| Fonte "portal" (opcional) | Login e download com Playwright. Os seletores são gravados por você com `playwright codegen`; as credenciais ficam só em variáveis de ambiente; a sessão fica só na memória |
| Leitura | Reconhece colunas por sinônimo (PMC, PF, EAN, TUSS, laboratório, apresentação...), aceita mapeamento manual, largura fixa e centavos implícitos |
| Histórico | SQLite com uma linha por edição. **Nunca sobrescreve.** Reimportar o mesmo arquivo é ignorado (SHA-256) |
| Relatório de mudanças | CSV por edição: preços alterados (com %), itens novos e removidos. Serve para avisar a clínica quando o contraste mudou de preço |
| `esperado` | Preço da edição vigente na data × (1 + ajuste do convênio) × quantidade. Exemplo testado: PMC R$ 150,00, ajuste −15%, resulta em R$ 127,50 |
| `status` | Última edição e alerta de atraso: código de saída 2 se passar de `alerta_dias_sem_edicao` |

**Agendamento:** cron (Linux/macOS) ou Agendador de Tarefas (Windows) às 07:10. Os comandos estão no topo do arquivo. **Não use GitHub Actions em repositório público**: a tabela ficaria exposta.

**Ligação com o resto da base:**
- o ajuste por convênio ("Brasíndice PMC −15%") vem do `modelo_cadastro_convenio.csv` (campo `tabela_medicamentos`);
- o valor esperado alimenta a checagem de **subpagamento silencioso** (seção 5.1) para contraste e medicamento (`codigoTabela` 20).

**Cuidados antes de ligar:**
1. **Contrato da assinatura.** O Brasíndice é conteúdo licenciado. Confirme por escrito se o contrato permite:
   - download automatizado (modo portal);
   - uso dos preços para conferir guias de clínicas clientes.

   Se a licença for por estação ou por empresa, talvez cada clínica precise da própria assinatura.
2. **Coluna certa.** Quando o arquivo traz preço por alíquota de ICMS, aponte a coluna da alíquota usada no Paraná (confirme com o contador) e o tipo de preço que o contrato manda usar (PMC ou PF).
3. **Primeira edição real.** Rode `inspecionar`, confira as colunas reconhecidas e ajuste o `brasindice_config.json`. Sem coluna de preço reconhecida, a importação para com erro, de propósito.
4. **Alternativa pública para medicamentos:** a tabela CMED da Anvisa (preço máximo). Não substitui o Brasíndice quando o contrato cita Brasíndice; serve como teto de referência.

---

## 15. brasindice-robot — o formato real do Brasíndice

**O que é.** Robô em Java (MIT, 2020–2021, autor Tiago Daniel Teixeira). Fluxo: entra no portal do Brasíndice, baixa o instalador da edição, instala no Windows, abre o programa, exporta os arquivos TXT por atalhos de teclado e lê o banco Firebird (`.GDB`) da instalação. Era o único dos 11 repositórios com o **formato real** da tabela. O código não foi copiado: o formato foi reimplementado no `brasindice_diario.py`.

### 15.1 Layout do TXT exportado (agora lido automaticamente)

- Codificação ISO-8859-1, sem cabeçalho, campos entre aspas separados por `","`.
- Quatro arquivos por edição: **PMC**, **PFB** (preço de fábrica), **Solução** e **Material**. O nome do arquivo diz a categoria.
- 15 campos (16 quando a exportação traz o EAN):

| # | Campo | Uso na Tissify |
|---|---|---|
| 0–1 | Código e nome do laboratório | Parte da chave |
| 2–3 | Código e nome do medicamento | Parte da chave; busca |
| 4–5 | Código e descrição da apresentação | Parte da chave (laboratório + medicamento + apresentação) |
| 6 | Preço da embalagem | PMC ou PF, conforme o campo 8 |
| 7 | Quantidade da fração | Unidades por embalagem |
| 8 | Tipo de preço (PMC/PFB) | Decide a coluna |
| 9 | Preço da fração | Para convênio que paga por ampola ou comprimido |
| 10 | Número da edição | O número vem do arquivo, não do nome |
| 11 | IPI | Guardado |
| 12 | Portaria PIS/COFINS (S/N) | Guardado; separa lista positiva/negativa |
| 13 | EAN (só na versão de 16 campos) | Busca |
| 13/14 | Código Brasíndice TISS (10 dígitos) | Busca; é o código que vai na guia em algumas operadoras |
| 14/15 | TUSS (8 dígitos) | Busca |

O `brasindice_diario.py` reconhece esse layout sozinho. Junta PMC e PFB do mesmo item numa linha, guarda o preço da fração separado para PMC e PF e marca uso restrito hospitalar quando a descrição diz "RESTRITO HOSP".

### 15.2 Banco Firebird da instalação (`.GDB`)

| Tabela | Conteúdo | Para que serve |
|---|---|---|
| `BRAPRECOS` | Preços, com `ALIQ1` a `ALIQ6` (um preço por alíquota de ICMS) | O TXT traz uma alíquota só; o banco traz todas |
| `BRAESTADOS` | Estado → alíquota | Diz qual coluna `ALIQn` vale para o PR |
| `BRAPARAMETROS` | Número e data da edição | Confirma a edição |
| `BRANOVOS` / `BRAEXCLUIDOS` | Itens que entraram e saíram na edição | Confere o relatório de mudanças |

Comando novo: `python brasindice_diario.py gdb-para-csv CAMINHO.GDB`. Exporta essas tabelas para CSV e põe os preços na pasta de entrada. Precisa do pacote `firebird-driver` e do cliente Firebird. A senha vem de `BRASINDICE_GDB_SENHA` (padrão de fábrica do Firebird: `masterkey`). **Não foi testado com um banco real**: não havia um `.GDB` disponível.

### 15.3 Melhorias no `brasindice_diario.py` (v4)

- Lê o layout de exportação; com cabeçalho e largura fixa continua funcionando.
- Junta vários arquivos da mesma edição (PMC + PFB + Solução + Material) sem duplicar item. Para se o número dentro do arquivo não bater com o informado.
- Relatório de mudanças: só marca "removido" quando a categoria já chegou na edição nova. Assim, um arquivo de Material atrasado não aparece como milhares de remoções.
- `esperado --tipo PMC | PF | FRACAO_PMC | FRACAO_PF`; busca por EAN, TUSS, código Brasíndice TISS ou chave.
- Testado com dados fictícios: duas edições, PMC + PFB + Material; PMC R$ 150,00 → R$ 157,50 (+5%); valor esperado com −15% na edição nova = R$ 133,88; PF R$ 380,00; fração PMC R$ 100,00.

### 15.4 O que NÃO copiar do robô

1. **Automação de teclado e mouse** no instalador e no programa: quebra com qualquer mudança de tela, resolução ou versão do Windows.
2. **Credenciais na URL e login por HTTP sem TLS**: a senha trafega aberta e fica em log de proxy e histórico.
3. **Senha "criptografada" em Base64**: Base64 não é criptografia. Use variável de ambiente ou o cofre do sistema.
4. **URLs do portal (2020)**: não foi possível verificar se ainda valem; o site do Brasíndice não abre deste ambiente. Confira com a sua assinatura.

### 15.5 Caminho recomendado

1. Ver com o Brasíndice como a assinatura entrega a tabela hoje e o que o contrato permite (tarefa 7 da seção 12).
2. Se for pelo programa: exportar os 4 TXT a cada edição (é rápido e manual) e soltar na pasta de entrada. A rotina diária faz o resto.
3. Se precisar do preço por alíquota do PR: usar `gdb-para-csv` no banco da instalação.
4. Só automatizar o download depois de confirmar o contrato, e nunca pela interface gráfica.

---

## 16. Novidades da ANS no Tissify, todo dia (repositório ans-app + `ans_monitor.py`)

**Resposta direta.** Dá para **detectar** automaticamente quase tudo o que a ANS publica. **Aplicar** automaticamente, não, e não deve. Uma norma nova precisa de leitura humana para saber:
- quando vale;
- qual é o prazo de adoção (versão TISS nova costuma ter meses de convivência);
- a quem se aplica.

Trocar o XSD ou a tabela de glosas no dia em que saem quebraria o envio de guias que as operadoras ainda recebem na versão anterior. O desenho certo tem três etapas:
1. **o robô detecta e filtra;**
2. **você lê e decide;**
3. **a mudança entra na base (tabela 38, XSD, checklist, cadastro de convênio) com data de vigência.**

"Qualquer documento" também é escopo demais. A ANS publica muito sobre planos, consumidores e operadoras, e quase nada disso afeta faturamento de clínica. Por isso o monitor pontua cada novidade.

### 16.1 O que o repositório ans-app tem

- **Sem licença:** reimplementado, nada copiado.
- **Escopo:** BI das demonstrações contábeis das operadoras (sinistralidade, liquidez, provisões) e do cadastro de operadoras (CADOP), com agendamento mensal e aviso por webhook.
- **Aproveitado:**
  - os endereços de dados abertos (`dadosabertos.ans.gov.br/FTP/PDA/`, CADOP);
  - o registro ANS sempre com 6 dígitos (`5711` = `005711`);
  - a lição mais cara do projeto: **os valores da ANS vêm em formato brasileiro (`30.941.701.628,46`)**. Ler sem `decimal=","` zerou os centavos e fez o total de 2024 parecer 13 vezes menor. Os autores chegaram a culpar uma "lacuna da ANS" que não existia. É a mesma regra do item "dinheiro em centavos" da seção 4.
- **Não copiar:**
  - `verify=False` (desliga a checagem do certificado);
  - URLs de anexos fixas no código;
  - a busca de "ANEXO I" pelo texto do link, que também casa com "ANEXO II" e troca um arquivo pelo outro;
  - anos fixos (2023 e 2024) no download.

### 16.2 O que o `ans_monitor.py` faz (testado com páginas simuladas; só biblioteca padrão)

| Fonte (tipo) | O que vira novidade |
|---|---|
| Notícias da ANS (página) | Link novo de notícia |
| Página do Padrão TISS (página, peso extra, baixa anexos) | Componente novo (XSD, terminologia), nova versão; o ZIP é baixado com SHA-256 |
| Consultas públicas (página) | Consulta nova |
| Dados abertos PDA (listagem) | Pasta ou arquivo novo; sempre ao menos MÉDIA |
| CADOP (arquivo) | Operadora que saiu da lista de ativas; operadora nova no PR; **operadora de cliente ausente = ALTA** |
| Qualquer feed RSS/Atom | Item novo |

- **Linha de base:** a primeira leitura só registra o que já existe; nada vira novidade. A partir da segunda, só entra o que é novo.
- **Relevância:** soma de pesos de palavras-chave, todos editáveis no JSON. Exemplos: glosa 6, recurso de glosa 8, Tabela 38 8, TISS 5, TUSS 5, contratualização 5, liquidação 6, ressonância 3. A pontuação define a prioridade ALTA, MÉDIA ou BAIXA.
- **Saídas:**
  - relatório do dia em Markdown e CSV;
  - aviso por webhook (Slack, Teams, Discord, Google Chat), com a URL guardada numa variável de ambiente;
  - código de saída 3 quando há novidade ALTA, para o agendador destacar;
  - `marcar ID --status lido|aplicado|ignorar` registra o que foi feito, como trilha de auditoria.
- **Teste:** duas "visitas" simuladas.
  - Na primeira, nenhuma novidade.
  - Na segunda, 8 novidades. Ficaram como ALTA:
    - a notícia "nova versão do Padrão TISS com mudança no recurso de glosa";
    - o XSD 4.03 (que foi baixado);
    - a RN de prazos de pagamento a prestadores;
    - a pasta nova da TUSS nos dados abertos;
    - a operadora de cliente que saiu do cadastro.
  - "Campanha de vacinação" ficou como BAIXA.

### 16.3 Limites (leia antes de confiar)

1. **As URLs não foram conferidas.** Os sites do governo não abriram no ambiente onde o código foi escrito. Na primeira vez, rode `testar-fontes` num computador seu e corrija o que falhar no `ans_monitor_config.json`.
2. **Página HTML muda de layout.** O monitor compara links, não o visual. Se o gov.br reorganizar a página, aparecem muitos "links novos" de uma vez. Marque-os como `ignorar` e siga.
3. **O Diário Oficial ficou de fora.** A RN sai antes no DOU. A API oficial do DOU (INLABS) exige cadastro. Com cadastro, dá para adicionar como fonte. Até lá, a notícia da ANS costuma sair no mesmo dia.
4. **Saída do CADOP não é prova de liquidação.** Pode ser cancelamento, incorporação ou mudança de registro. Serve de alerta para conferir e para segurar o faturamento, não de conclusão.
5. **gov.br e certificado:** se der erro de certificado, instale a cadeia ICP-Brasil e aponte `SSL_CERT_FILE`. Nunca desligue a verificação.

### 16.4 Como cada novidade entra no Tissify

| Novidade | O que atualizar | Onde |
|---|---|---|
| Versão nova do Padrão TISS | Baixar o XSD, rodar `validar_xsd()` em lotes reais, anotar a data em que cada operadora passa a exigir | `tissify_tiss.py`, cadastro do convênio (`versao_tiss`) |
| Tabela 38 ou TUSS nova | Comparar com `tabela38_glosas_consolidada.csv` (códigos novos, descrições alteradas) | Tabela 38 consolidada |
| RN de contratualização ou prazos | Prazos de pagamento, recurso e reajuste | `modelo_cadastro_convenio.csv`, seção 5.4 |
| Rol e DUT | Cobertura de exames de imagem e laboratório (motivo de glosa "não coberto") | Checklist pré-envio |
| Operadora fora do CADOP | Avisar a clínica, rever o faturamento em aberto daquela operadora | Fila de recurso, contas a receber |
| Consulta pública sobre prestadores | Avaliar participação e virar conteúdo de LinkedIn | Marketing (seção 8) |

**Ideia de produto:** um resumo semanal "o que mudou na ANS e o que isso muda no seu faturamento", enviado às clínicas. Custo baixo com o monitor pronto, e posiciona a Tissify como quem acompanha a regra por elas.
