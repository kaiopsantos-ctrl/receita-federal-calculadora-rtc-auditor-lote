---
name: tissify-recurso-glosa
description: Analisar uma glosa de convênio e preparar o recurso para clínica de imagem ou laboratório no tom da Tissify — identificar o código na Tabela 38, decidir se cabe recurso, listar o anexo que prova o ponto, escrever a justificativa curta (até 500 caracteres) e montar o espelho para aprovação da clínica. Use quando o usuário trouxer um código de glosa, um demonstrativo, uma lista de glosas ou pedir texto de recurso.
---

# Recurso de glosa (Tissify)

## Passo a passo
1. **Código.** Procure em `tabela38_glosas_consolidada.csv`. Mostre código, descrição e categoria. Se `fonte` for `DIVERGENTE` ou só uma fonte, avise que precisa conferir na Tabela 38 oficial da ANS. Nunca invente descrição.
2. **Cabe recurso?** Separe:
   - **Erro da clínica que não se prova** (dado errado, documento inexistente): não recorrer. Registre a causa para o checklist pré-envio.
   - **Erro da clínica que se corrige**, com documento que já existe (assinatura, pedido, laudo): recorrer anexando o documento.
   - **Erro ou interpretação da operadora** (senha emitida, valor contratado, duplicidade aparente): recorrer.
   - **Fora do prazo contratual**: não recorrer; registrar a perda.
3. **Prazo.** É o do contrato da operadora. Se não souber, pergunte. O código 2907 ("180 dias") é um motivo de glosa, não regra geral.
4. **Prioridade.** Valor glosado ÷ dias restantes. Glosa de valor muito pequeno vai para o fim da fila.
5. **Justificativa.** Até 500 caracteres, frases curtas, cite guia, senha, procedimento, data e valor. Uma ideia: o fato que prova o ponto e o pedido. Modelos-base:
   - Autorização: "Procedimento {tuss} da guia {guia}, realizado em {data}, autorizado previamente pela operadora sob a senha {senha}. Solicitamos a revisão e o pagamento de {valor}."
   - Duplicidade (bilateral, regiões ou sessões distintas): "Não há duplicidade: são execuções distintas do procedimento {tuss}, registradas sob a senha {senha}." + laudo.
   - Valor: "O valor cobrado segue a tabela contratada vigente em {data} ({contratado}). Foi liberado {pago}. Solicitamos o complemento de {glosado}."
   - Documento faltante: "Segue [laudo / pedido médico / guia assinada] referente à guia {guia}."
6. **Espelho para aprovação.** Tabela com guia, código, valor, justificativa e anexo, mais o total e o campo "aprovado por / data". Nada é enviado sem essa aprovação.

## Não fazer
- Citar lei, RN ou súmula sem número verificado. Atenção: a RN 305 foi substituída pela RN 501/2022 (TISS); a RN 503/2022 trata de contratos.
- Tom de ameaça, "notificação extrajudicial" ou "prazo peremptório". A Tissify fala calma e concreta.
- Prometer reversão ou porcentagem de recuperação.
- Usar códigos inventados (9901, 9902) ou as tabelas do auditaglosa e do GlosaZero.
- Incluir nome de paciente em exemplo.

## Glosas do próprio recurso (evitar)
- 2901 revisão inválida;
- 2903 sem justificativa;
- 2904 recurso duplicado para a mesma guia ou protocolo;
- 2906 número de guia inválido;
- 2907/2909 prazo.
