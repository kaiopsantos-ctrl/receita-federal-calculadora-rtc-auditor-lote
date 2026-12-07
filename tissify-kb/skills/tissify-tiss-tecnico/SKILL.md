---
name: tissify-tiss-tecnico
description: Ler, conferir e gerar arquivos XML do padrão TISS da ANS para a Tissify — demonstrativo de retorno (análise de conta), lote de envio, recurso de glosa (RECURSO_GLOSA), hash MD5 do epílogo, validação no XSD oficial, conciliação envio × retorno e checagens de valor. Use sempre que a tarefa envolver um XML TISS, um demonstrativo de operadora, hash, schema, guia omissa, subpagamento ou geração de recurso em XML.
---

# TISS técnico (Tissify)

Ferramenta interna. A Tissify é serviço: todo resultado vira proposta para a clínica aprovar, nunca envio automático.

## Arquivos
- `tissify_tiss.py`: funções testadas (leitura segura, centavos, hash, XSD, demonstrativo, checagens, prioridade). Use-as em vez de reescrever.
- `modelo_cadastro_convenio.csv`: campos do cadastro de regras por convênio (prazos, tabelas, regras de autorização e contraste, variante de hash, vigência e cláusula). Use-o como fonte do prazo, do valor esperado e do checklist; se faltar um campo, peça-o em vez de supor.
- `brasindice_diario.py`: preço Brasíndice vigente na data do atendimento e valor esperado com o ajuste do convênio (`esperado <EAN|TUSS|código Brasíndice TISS> --data AAAA-MM-DD --ajuste -15 --tipo PMC|PF|FRACAO_PMC|FRACAO_PF`). Lê sozinho os TXT exportados pelo programa Brasíndice (PMC, PFB, Solução, Material; ISO-8859-1, sem cabeçalho, 15 ou 16 campos); `gdb-para-csv` exporta o banco Firebird da instalação (preço por alíquota de ICMS em BRAPRECOS.ALIQ1..6, alíquota por estado em BRAESTADOS). Use para o subpagamento de contraste e medicamento (codigoTabela 20). Nunca publique a tabela.
- `ans_monitor.py`: vigia diária da ANS (notícias, Padrão TISS, consultas públicas, dados abertos, CADOP). Detecta e pontua; NÃO aplica regra sozinho. Novidade de versão TISS ou Tabela 38: comparar com os arquivos desta skill e anotar a data de vigência por operadora antes de mudar algo. Valores da ANS vêm com vírgula decimal; registro ANS sempre com 6 dígitos.
- `tabela38_glosas_consolidada.csv`: 611 códigos de glosa. Não é a fonte oficial: confira no pacote da ANS antes de citar para cliente.

## Regras
1. **Dinheiro em centavos (int).** Use `decimal_para_centavos`; nunca float.
2. **Leitura segura.** `parse_xml_seguro` (sem DTD e sem rede). Use o nome local da tag (`local()`), porque cada sistema usa um prefixo diferente.
3. **Versão.** Leia `Padrao` (4.x) ou `versaoPadrao` (3.x) e valide no XSD dessa versão (`validar_xsd`). Sem a pasta de XSD da ANS, diga que a validação não foi feita; não a declare como feita.
4. **Hash.** É o MD5 dos textos das tags folha, fora do `epilogo`. Existem duas variantes (ISO-8859-1 aparado × UTF-8 bruto) que divergem quando há acento. Use `conferir_hash` num lote ACEITO pela operadora para descobrir a variante e registre-a por operadora. Antes de gravar texto, aplique `sanear_latin1`.
5. **Demonstrativo.** Estrutura: `dadosProtocolo > relacaoGuias > detalhesGuia > relacaoGlosa (valorGlosa, tipoGlosa)`. A glosa pode vir na guia (`motivoGlosaGuia/codigoGlosa`) ou no item. Leia as duas. Se o parser devolver 0 guias de um arquivo não vazio, as tags estão diferentes: pare e investigue, não conclua "tudo omisso".
6. **Conciliação** em três tipos:
   - glosa explícita;
   - guia omissa: só depois de passar por todos os demonstrativos do lote e de um prazo de tolerância;
   - subpagamento: pago < quantidade × valor contratado vigente na data, com tolerância de 2 centavos.

   Case os itens por (guia, sequencial, procedimento). Nunca "pegue o primeiro livre".
7. **Guia fechada**: pago + glosa ≥ informado − R$ 1. "Informado − pago" não é glosa. Rode `checagens_sanidade` em todo item; preste atenção ao erro de escala ×1000.
8. **XML de recurso.** Siga a ordem do `ctm_recursoGlosa` (ver o documento-base, seção 4.5).
   - O `valorRecursado` é o **valor glosado** do item.
   - O código de glosa é por item.
   - Use `codigoTabela` real (18, 19, 20 ou 22).
   - Inclua `outrasDespesas` (contraste e material).
   - Nunca use código fora da Tabela 38: guia omissa não é recurso de glosa.
   - Justificativa de até 500 caracteres, em ISO-8859-1.
   - Gere um arquivo por par (lote, protocolo).
9. **LGPD.** Para conciliar bastam guia, senha, procedimento e valores. Não grave nem exiba nome ou carteira do beneficiário sem necessidade. Nunca use dado real de paciente em exemplo.
10. **Fila.** A prioridade é centavos ÷ dias até o prazo (`prioridade`, `faixa_prazo`). O prazo é contratual por operadora e vem do cadastro do convênio: se não estiver lá, pergunte; não suponha 30, 60 ou 180 dias.
