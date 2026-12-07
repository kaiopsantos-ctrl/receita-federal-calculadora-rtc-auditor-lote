---
name: project-tissify-base-repos
description: Conclusões da análise de 8 repositórios de glosa/TISS para a Tissify (dez/2026) e onde está o material
type: project
---
Em 07/12/2026 foram analisados 9 repositórios (Faturamento, gerador-de-recurso-de-glosa-ans, Glosas-XML-para-Excel, assistente-glosas-tiss, glosa-aberta, GlosaZero, auditaglosa, ValidadorDeTISS, receita-federal auditor-lote). O material consolidado está em tissify-kb/ (branch claude/funny-fermat-nlrlmr do repo receita-federal-calculadora-rtc-auditor-lote): documento-base, tabela38 consolidada (611 códigos), tissify_tiss.py e 3 skills.

**Why:** nenhum repo é motor confiável; o valor está na Tabela 38, no XML de recurso/hash/XSD, nos conceitos de conciliação e nos números com fonte do glosa-aberta.

**How to apply:** antes de construir algo TISS para a Tissify, partir de tissify-kb/; não reusar código de GlosaZero, gerador-de-recurso, assistente e auditaglosa (sem licença); não usar as tabelas de glosa do auditaglosa nem do GlosaZero (erradas).

- ans-app (kaiopsantos-ctrl, sem licença, Leandro Costa, 2026): BI das demonstrações contábeis e do CADOP. Aproveitados os endereços de dados abertos, o registro com 6 dígitos e a lição do decimal com vírgula. Virou a seção 16 e o ans_monitor.py.
