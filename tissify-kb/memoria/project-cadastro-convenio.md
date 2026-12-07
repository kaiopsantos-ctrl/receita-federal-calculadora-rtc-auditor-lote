---
name: project-cadastro-convenio
description: Regras por convênio da Tissify ficam em cadastro versionado (modelo_cadastro_convenio.csv), com fonte e vigência
type: project
---
As regras de cobrança de cada convênio (prazos, tabelas e ajustes, autorização, contraste, bilaterais, variante de hash, versão TISS) ficam em tissify-kb/modelo_cadastro_convenio.csv, que tem 35 campos. A ideia veio do repositório kaiopsantos-ctrl/Faturamento, cujo código é descartável.

**Why:** prazo de recurso, valor esperado e checklist pré-envio dependem dessas regras, e o diferencial da Tissify é não depender de uma pessoa da clínica.

**How to apply:** toda regra tem cláusula de origem e vigência; nunca sobrescrever, e sim fechar a vigência e criar linha nova; campo sem fonte = [PENDENTE]. Prazo nunca é suposto.
