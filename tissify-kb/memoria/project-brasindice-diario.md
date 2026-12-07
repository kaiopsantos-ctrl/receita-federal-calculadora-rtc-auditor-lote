---
name: project-brasindice-diario
description: Como a Tissify mantém o Brasíndice atualizado (rotina diária por edição) e os limites de licença
type: project
---
A rotina tissify-kb/codigo/brasindice_diario.py verifica todo dia se há edição nova, importa com histórico (SQLite, nunca sobrescreve), gera o CSV de mudanças e calcula o valor esperado (preço vigente na data do atendimento × ajuste do convênio).

**Why:** o Brasíndice sai por edição, não muda diariamente; para conferir guia importa o preço vigente na data do atendimento. O LoadCenter (kaiopsantos-ctrl/LoadCenter_LC-download-site) é só um site de produto proprietário, sem código reaproveitável.

**How to apply:** a fonte padrão é a pasta (arquivo recebido pelo canal oficial); o modo portal só se o contrato da assinatura permitir. Nunca publicar a tabela nem rodar em repositório público. Confirmar a coluna de ICMS do PR e PMC×PF conforme o contrato.
