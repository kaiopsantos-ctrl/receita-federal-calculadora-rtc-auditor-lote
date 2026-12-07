---
name: tissify-diagnostico-faturamento
description: Montar o diagnóstico de faturamento (oferta de entrada da Tissify) e o relatório mensal por convênio para clínica de imagem ou laboratório, a partir de XML de retorno, demonstrativos ou planilhas exportadas do sistema da clínica. Use quando pedirem diagnóstico, análise de glosas de um período, relatório ao cliente, indicadores por convênio ou curva ABC de glosa.
---

# Diagnóstico de faturamento (Tissify)

O objetivo é mostrar à clínica onde o dinheiro fica parado ou se perde, com dados que ela já tem. Trabalhe com relatórios sem dados de paciente ou sob termo de confidencialidade (LGPD).

## Entradas aceitas
- XML de demonstrativo de retorno (use a skill `tissify-tiss-tecnico` / `tissify_tiss.ler_demonstrativo`);
- XML de lotes enviados, para cruzar com o retorno e achar guias omissas;
- planilha exportada do sistema da clínica: detecte o separador e a codificação; mapeie colunas por nome.

## Blocos do relatório (nesta ordem)
1. **Resumo em 3 frases**: o achado mais caro, o mais urgente e o mais fácil de evitar.
2. **Conciliação**:
   - informado, pago, glosado e pendente (guias não fechadas).
   - Explique: "informado − pago" não é tudo glosa.
   - A cascata do resíduo: sem retorno → preestabelecido → pacote → fornecimento direto → pago maior → restante.
3. **Guias omissas**: enviadas e sem resposta em nenhum demonstrativo. Ação: cobrar ou reapresentar.
4. **Top motivos por convênio em R$**, com código e descrição da Tabela 38 e curva ABC (A até 80% do valor, B até 95%).
5. **Fila de recurso**: valor glosado ÷ dias até o prazo; faixas Crítico ≤ 5 dias, Atenção ≤ 15, No prazo, Prescrito; "R$ que vencem em 7 dias".
6. **Erros de processo evitáveis**, em formato de apontamento: código, severidade, campo, mensagem, ação, fundamentação. Viram o checklist pré-envio.
7. **Alertas de dados**: escala ×1000, pago > informado, glosa > informado.
8. **O que não se pode concluir** com estes dados.

## Indicadores mensais por convênio
- % de glosa (glosado ÷ informado, só guias fechadas);
- R$ retido (aberto + em recurso);
- R$ recuperado;
- prazo médio de processamento;
- quantidade de guias omissas;
- top 5 motivos.

## Regras de prova
- Separe **Fato** (está no arquivo), **Inferência** (dedução) e **Hipótese** (precisa confirmar).
- Nenhum número de mercado sem fonte. Os únicos publicáveis hoje são do estudo glosa-aberta (ANS 2025, internações hospitalares, não clínica): 42% das internações com alguma glosa (48,5% no PR); 6,6% a 7,2% em valor. Sempre dizer que é hospitalar.
- Não projetar ganho anual nem prometer recuperação. Onde faltar prova: `[PROVA PENDENTE: ...]`.
- Valores no formato brasileiro (R$ 1.234,56). Use `brl()`.
- Texto final no tom da skill `tissify-copy`: frases curtas, para ler no celular.
