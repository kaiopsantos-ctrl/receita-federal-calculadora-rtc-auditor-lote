---
name: project-ans-monitor
description: Como a Tissify acompanha novidades da ANS (monitor diário) e por que não aplica regra automaticamente
type: project
---
tissify-kb/codigo/ans_monitor.py lê fontes da ANS (notícias, página do Padrão TISS, consultas públicas, dados abertos PDA, CADOP, feeds RSS), registra só o que é novo em relação à leitura anterior (SQLite), pontua por palavras-chave (glosa, TISS, TUSS, contratualização, liquidação, imagem, laboratório) e gera relatório e webhook. Também avisa quando uma operadora de cliente some da lista de ativas.

**Why:** o usuário quer as atualizações da ANS no Tissify automaticamente. Detectar pode ser automático; aplicar não, porque toda norma tem vigência e prazo de adoção, e trocar o XSD ou a Tabela 38 no dia em que saem quebra o envio de guias. Fluxo: robô detecta → humano decide → base atualizada com data de vigência.

**How to apply:** as URLs padrão NÃO foram verificadas (gov.br inacessível no ambiente de desenvolvimento); rodar `testar-fontes` na máquina do usuário. Não copiar do kaiopsantos-ctrl/ans-app (sem licença, `verify=False`, URLs fixas). Lição do ans-app: valores da ANS vêm com vírgula decimal; ler sem `decimal=","` zerou os centavos. Registro ANS sempre com 6 dígitos. O DOU (INLABS) exige cadastro e ainda não é fonte.
