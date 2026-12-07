"""Utilitários TISS para a ferramenta interna da Tissify.

Reescrito do zero a partir das ideias encontradas em 8 repositórios analisados
(ver TISSIFY_BASE_CONHECIMENTO.md). Nenhum trecho foi copiado literalmente de
repositório sem licença.

Dependência única: lxml (pip install lxml).

O que está aqui:
- parse_xml_seguro: lê XML TISS sem DTD/entidades/rede, tentando as codificações comuns.
- local: nome da tag sem namespace (ans:, tiss:, ns2:...).
- decimal_para_centavos / centavos_para_str: dinheiro sempre em inteiro (centavos).
- hash_epilogo: MD5 do epílogo TISS, nas duas variantes de codificação encontradas.
- conferir_hash: compara o hash gravado no arquivo com o recalculado.
- validar_xsd: valida contra o schema oficial da ANS (você baixa o pacote no portal da ANS).
- ler_demonstrativo: lê o demonstrativo de análise de conta (retorno) item a item.
- checagens_sanidade: regras aritméticas (guia fechada, escala x1000, pago > informado...).
- prioridade: R$ glosado / dias até o prazo, para ordenar a fila de recurso.

ATENÇÃO: os nomes de tag do demonstrativo seguem o padrão TISS 3.x/4.x
(relacaoGuias > detalhesGuia > relacaoGlosa). Confirme no XSD da versão que cada
operadora usa antes de confiar no resultado. Teste sempre com um XML real.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from lxml import etree

NS_ANS = "http://www.ans.gov.br/padroes/tiss/schemas"

# ---------------------------------------------------------------- leitura segura


def _parser() -> etree.XMLParser:
    return etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False,
                           huge_tree=False, remove_comments=True)


def parse_xml_seguro(dados: bytes | str | Path) -> etree._Element:
    """Lê XML TISS. Aceita caminho, bytes ou texto. Rejeita DOCTYPE (proteção XXE)."""
    if isinstance(dados, Path) or (isinstance(dados, str) and not dados.lstrip().startswith("<")):
        dados = Path(dados).read_bytes()
    if isinstance(dados, str):
        dados = dados.encode("utf-8")
    if b"<!DOCTYPE" in dados[:2048].upper():
        raise ValueError("XML com DOCTYPE recusado (risco de XXE).")
    try:
        return etree.fromstring(dados, _parser())
    except etree.XMLSyntaxError:
        # Arquivos de sistemas antigos às vezes declaram UTF-8 e gravam Latin-1 (ou o contrário).
        for enc in ("iso-8859-1", "windows-1252", "utf-8"):
            try:
                texto = dados.decode(enc)
            except UnicodeDecodeError:
                continue
            texto = re.sub(r"^<\?xml[^>]*\?>", "", texto.lstrip("﻿").lstrip())
            try:
                return etree.fromstring(texto.encode("utf-8"), _parser())
            except etree.XMLSyntaxError:
                continue
        raise


def local(elem) -> str:
    tag = elem.tag if isinstance(elem.tag, str) else ""
    return tag.split("}", 1)[-1].split(":", 1)[-1]


def filhos(elem, nome: str):
    return [c for c in elem if isinstance(c.tag, str) and local(c) == nome]


def filho(elem, nome: str):
    f = filhos(elem, nome)
    return f[0] if f else None


def texto(elem, *caminho: str, padrao: str = "") -> str:
    atual = elem
    for nome in caminho:
        if atual is None:
            return padrao
        atual = filho(atual, nome)
    return (atual.text or "").strip() if atual is not None and atual.text else padrao


def descendentes(elem, nome: str):
    return [e for e in elem.iter() if isinstance(e.tag, str) and local(e) == nome]


def versao_tiss(root) -> str:
    for nome in ("Padrao", "versaoPadrao"):
        d = descendentes(root, nome)
        if d and d[0].text:
            return d[0].text.strip()
    return ""


# ---------------------------------------------------------------- dinheiro


def decimal_para_centavos(bruto: str | None) -> int:
    """'1.234,56' | '1,234.56' | '1234.56' | 'R$ 10,00' -> centavos (int)."""
    if bruto is None:
        return 0
    s = re.sub(r"[^\d,.\-]", "", str(bruto))
    if not s or s in "-.,":
        return 0
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return int((Decimal(s) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except InvalidOperation:
        return 0


def centavos_para_str(c: int) -> str:
    """Formato do XML TISS: 1234.56"""
    sinal = "-" if c < 0 else ""
    c = abs(c)
    return f"{sinal}{c // 100}.{c % 100:02d}"


def brl(c: int) -> str:
    """Formato de relatório: R$ 1.234,56"""
    s = f"{abs(c) / 100:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return ("-R$ " if c < 0 else "R$ ") + s


def data_tiss(bruto: str) -> dt.date | None:
    bruto = (bruto or "").strip()[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(bruto, fmt).date()
        except ValueError:
            pass
    return None


# ---------------------------------------------------------------- hash do epílogo

TROCAS_LATIN1 = {"–": "-", "—": "-", "“": '"', "”": '"', "‘": "'",
                 "’": "'", "…": "...", " ": " "}


def sanear_latin1(s: str) -> str:
    """Troca caracteres que não existem em ISO-8859-1 (comuns em texto colado do Word)."""
    for a, b in TROCAS_LATIN1.items():
        s = s.replace(a, b)
    return s.encode("iso-8859-1", errors="ignore").decode("iso-8859-1")


def _concat_folhas(root, strip: bool) -> str:
    partes = []
    for e in root.iter():
        if not isinstance(e.tag, str):
            continue
        if local(e) == "epilogo" or any(local(a) == "epilogo" for a in e.iterancestors()):
            continue
        if len([c for c in e if isinstance(c.tag, str)]) == 0 and e.text is not None:
            partes.append(e.text.strip() if strip else e.text)
    return "".join(partes)


def hash_epilogo(root, variante: str = "latin1") -> str:
    """MD5 da concatenação dos textos das tags folha, fora do epílogo.

    Os repositórios divergem na codificação usada antes do MD5:
      'latin1' -> texto aparado e codificado em ISO-8859-1 (GlosaZero)
      'utf8'   -> texto como está, codificado em UTF-8 (gerador-de-recurso)
    Para conteúdo só ASCII as duas dão o mesmo resultado; com acento, não.
    Descubra a correta conferindo um lote que a operadora ACEITOU (conferir_hash).
    """
    if variante == "latin1":
        return hashlib.md5(sanear_latin1(_concat_folhas(root, True)).encode("iso-8859-1")).hexdigest()
    return hashlib.md5(_concat_folhas(root, False).encode("utf-8")).hexdigest()


def conferir_hash(root) -> dict:
    gravado = ""
    for ep in descendentes(root, "epilogo"):
        gravado = texto(ep, "hash").lower()
    calc = {v: hash_epilogo(root, v) for v in ("latin1", "utf8")}
    return {"gravado": gravado, **calc,
            "confere": gravado in calc.values() if gravado else None,
            "variante_que_confere": next((v for v, h in calc.items() if h == gravado), None)}


# ---------------------------------------------------------------- XSD oficial


def validar_xsd(root, pasta_schemas: str | Path, versao: str | None = None) -> list[str]:
    """Valida contra tissV<versao>.xsd (pacote oficial da ANS, pasta descompactada).

    Retorna a lista de erros (vazia = válido). Os XSDs da ANS importam outros
    arquivos (tissSimpleTypes, tissComplexTypes, xmldsig...); mantenha todos na mesma pasta.
    """
    versao = (versao or versao_tiss(root)).replace(".", "_")
    candidatos = list(Path(pasta_schemas).rglob(f"tissV{versao}.xsd"))
    if not candidatos:
        return [f"Schema tissV{versao}.xsd não encontrado em {pasta_schemas}"]
    schema = etree.XMLSchema(etree.parse(str(candidatos[0])))
    if schema.validate(root):
        return []
    return [f"linha {e.line}: {e.message}" for e in schema.error_log]


# ---------------------------------------------------------------- demonstrativo (retorno)


@dataclass
class ItemRetorno:
    protocolo: str
    lote: str
    guia_prestador: str
    guia_operadora: str
    senha: str
    data_realizacao: str
    codigo_tabela: str
    codigo_procedimento: str
    descricao: str
    informado: int
    liberado: int
    glosado: int
    codigos_glosa: list[str] = field(default_factory=list)


@dataclass
class GuiaRetorno:
    protocolo: str
    lote: str
    guia_prestador: str
    guia_operadora: str
    senha: str
    informado: int
    liberado: int
    glosado: int
    codigos_glosa_guia: list[str] = field(default_factory=list)
    itens: list[ItemRetorno] = field(default_factory=list)


def ler_demonstrativo(root) -> list[GuiaRetorno]:
    """Lê demonstrativoAnaliseConta. Não grava nome nem carteira do beneficiário (LGPD):
    para conciliar basta número da guia, senha e procedimento."""
    guias: list[GuiaRetorno] = []
    for prot in descendentes(root, "dadosProtocolo"):
        protocolo = texto(prot, "numeroProtocolo")
        lote = texto(prot, "numeroLotePrestador")
        for rg in filhos(prot, "relacaoGuias"):
            g = GuiaRetorno(
                protocolo=protocolo, lote=lote,
                guia_prestador=texto(rg, "numeroGuiaPrestador"),
                guia_operadora=texto(rg, "numeroGuiaOperadora"),
                senha=texto(rg, "senha"),
                informado=decimal_para_centavos(texto(rg, "valorInformadoGuia")),
                liberado=decimal_para_centavos(texto(rg, "valorLiberadoGuia")),
                glosado=decimal_para_centavos(texto(rg, "valorGlosaGuia")),
                codigos_glosa_guia=[texto(m, "codigoGlosa") for m in filhos(rg, "motivoGlosaGuia")],
            )
            for det in filhos(rg, "detalhesGuia"):
                proc = filho(det, "procedimento")
                glosas = filhos(det, "relacaoGlosa")
                g.itens.append(ItemRetorno(
                    protocolo=protocolo, lote=lote, guia_prestador=g.guia_prestador,
                    guia_operadora=g.guia_operadora, senha=g.senha,
                    data_realizacao=texto(det, "dataRealizacao"),
                    codigo_tabela=texto(proc, "codigoTabela") if proc is not None else "",
                    codigo_procedimento=texto(proc, "codigoProcedimento") if proc is not None else "",
                    descricao=texto(proc, "descricaoProcedimento") if proc is not None else "",
                    informado=decimal_para_centavos(texto(det, "valorInformado")),
                    liberado=decimal_para_centavos(texto(det, "valorLiberado")),
                    glosado=sum(decimal_para_centavos(texto(x, "valorGlosa")) for x in glosas),
                    codigos_glosa=[texto(x, "tipoGlosa") for x in glosas if texto(x, "tipoGlosa")],
                ))
            guias.append(g)
    return guias


# ---------------------------------------------------------------- checagens


def checagens_sanidade(informado: int, liberado: int, glosado: int) -> list[str]:
    """Regras aritméticas tiradas do estudo glosa-aberta (ficha técnica PDA 057 da ANS)."""
    alertas = []
    if informado <= 0:
        alertas.append("INFORMADO_ZERO_OU_NEGATIVO")
    if liberado < 0:
        alertas.append("PAGO_NEGATIVO")
    if glosado > informado > 0:
        alertas.append("GLOSA_MAIOR_QUE_INFORMADO")
    if liberado > informado > 0:
        alertas.append("PAGO_MAIOR_QUE_INFORMADO")
    if liberado > 0 and 999 <= informado / liberado <= 1001:
        alertas.append("ERRO_ESCALA_X1000 (vírgula perdida?)")
    if liberado + glosado < informado - 100:  # tolerância de R$ 1,00
        alertas.append("GUIA_NAO_FECHADA: pago + glosa < informado (pendência, NÃO é glosa)")
    if liberado + glosado > informado + 100:
        alertas.append("PAGO_MAIS_GLOSA_MAIOR_QUE_INFORMADO")
    return alertas


def prioridade(glosado: int, prazo: dt.date, hoje: dt.date | None = None) -> tuple[int, int]:
    """(dias_restantes, pontuacao). Pontuação = centavos glosados por dia restante.
    Prazo vencido -> pontuação 0 (vai para análise de prescrição, não para a fila)."""
    dias = (prazo - (hoje or dt.date.today())).days
    return dias, (0 if dias < 0 else glosado // max(1, dias))


def faixa_prazo(dias: int) -> str:
    if dias < 0:
        return "PRESCRITO"
    if dias <= 5:
        return "CRITICO"
    if dias <= 15:
        return "ATENCAO"
    return "NO_PRAZO"


if __name__ == "__main__":  # uso: python tissify_tiss.py retorno.xml
    import sys

    r = parse_xml_seguro(Path(sys.argv[1]))
    print("Versão TISS:", versao_tiss(r) or "?")
    print("Hash:", conferir_hash(r))
    for g in ler_demonstrativo(r):
        print(f"Guia {g.guia_prestador} prot {g.protocolo}: inf {brl(g.informado)} "
              f"lib {brl(g.liberado)} glosa {brl(g.glosado)} {g.codigos_glosa_guia}")
        for it in g.itens:
            print(f"   {it.codigo_procedimento} {brl(it.glosado)} {it.codigos_glosa} "
                  f"{checagens_sanidade(it.informado, it.liberado, it.glosado)}")
