---
name: reference-tiss-armadilhas
description: Armadilhas técnicas TISS confirmadas na análise (hash, demonstrativo, recurso, conciliação)
type: reference
---
- Hash do epílogo: duas variantes (ISO-8859-1 aparado × UTF-8 bruto) divergem com acento. A certa por operadora só se descobre num lote aceito (tissify_tiss.conferir_hash).
- Demonstrativo real: dadosProtocolo > relacaoGuias > detalhesGuia > relacaoGlosa(valorGlosa, tipoGlosa); glosa de guia em motivoGlosaGuia/codigoGlosa. Os nomes dadosGuia/guiaAnalisada (GlosaZero) provavelmente estão errados.
- No recurso, valorRecursado = valor glosado (não o total); código por item; incluir outrasDespesas; guia omissa não é recurso (9901 não existe).
- Guia fechada: pago + glosa ≥ informado − R$1. "Informado − pago" não é glosa.
- Prazo de recurso é contratual por operadora; 2907 ("180 dias") é descrição de motivo, não regra geral.
- A ANS não recebe motivo de glosa (ficha PDA 057).
