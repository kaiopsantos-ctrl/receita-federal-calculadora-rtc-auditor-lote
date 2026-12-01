"""Parser namespace-aware para XMLs fiscais brasileiros (NF-e 55, NFC-e 65, NFS-e 91) e arquivos ZIP."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from lxml import etree

from rfb_batch_auditor.models import BatchItemInput

NFE_NS = "http://www.portalfiscal.inf.br/nfe"
NFSE_NS = "http://www.sped.fazenda.gov.br/nfse"

MAX_ZIP_TOTAL_UNCOMPRESSED = 50 * 1024 * 1024  # 50 MB safety cap

# Mapeamento de código IBGE de UF (2 primeiros dígitos do município) para sigla
IBGE_UF_MAP: dict[str, str] = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
    "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
    "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}

CESTA_BASICA_NCMS = {"10063021", "07133399", "04022110", "11010010", "09012100", "15079011", "04072100"}
IS_DEFAULT_NCMS = {
    "22030000": 14.0,
    "22021000": 12.0,
    "24022000": 25.0,
    "22083020": 20.0,
    "87032310": 8.0,
    "27090010": 1.0,
}
SAUDE_NCMS = {"30049099", "30039099", "90189099"}
EDUCACAO_NBS = {"122011200", "122011100", "122021000"}
SAUDE_NBS = {"123011100", "123012100", "123021000"}


def _secure_xml_parser() -> etree.XMLParser:
    return etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        huge_tree=False,
        remove_comments=True,
    )


def _local(tag: str) -> str:
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _find_first(elem: etree._Element | None, *path_names: str) -> etree._Element | None:
    """Encontra primeiro elemento descendente seguindo nomes locais (independente de namespace)."""
    if elem is None:
        return None
    current: etree._Element | None = elem
    for name in path_names:
        if current is None:
            return None
        found = None
        for child in current:
            if _local(child.tag) == name:
                found = child
                break
        if found is None:
            # Tenta busca em profundidade apenas se caminho de 1 nível
            if len(path_names) == 1:
                for desc in current.iter():
                    if desc is not current and _local(desc.tag) == name:
                        found = desc
                        break
            else:
                return None
        current = found
    return current


def _find_all_children(elem: etree._Element | None, local_name: str) -> list[etree._Element]:
    if elem is None:
        return []
    return [child for child in elem if _local(child.tag) == local_name]


def _find_descendant(elem: etree._Element | None, local_name: str) -> etree._Element | None:
    if elem is None:
        return None
    for desc in elem.iter():
        if _local(desc.tag) == local_name:
            return desc
    return None


def _text(elem: etree._Element | None, *path_names: str, default: str = "") -> str:
    node = _find_first(elem, *path_names) if path_names else elem
    if node is None or node.text is None:
        return default
    return node.text.strip()


def _float_text(elem: etree._Element | None, *path_names: str, default: float = 0.0) -> float:
    raw = _text(elem, *path_names, default="")
    if not raw:
        return default
    try:
        return float(raw.replace(",", "."))
    except ValueError:
        return default


def _extract_year(dh_emi: str, default_year: int) -> int:
    if dh_emi and len(dh_emi) >= 4 and dh_emi[:4].isdigit():
        year = int(dh_emi[:4])
        if 2026 <= year <= 2035:
            return year
    return default_year


def _infer_goods_classification(ncm: str) -> tuple[str, str, str, bool, float | None]:
    """Retorna (cst, cClassTrib, setor, imposto_seletivo, aliquota_is) padrão quando XML não traz <IBSCBS>."""
    clean = "".join(ch for ch in ncm if ch.isdigit())
    if clean in CESTA_BASICA_NCMS:
        return "200", "200003", "Cesta Básica", False, None
    if clean in IS_DEFAULT_NCMS:
        return "000", "000001", "Bebidas / Seletivo", True, IS_DEFAULT_NCMS[clean]
    if clean in SAUDE_NCMS:
        return "200", "200031", "Saúde", False, None
    if clean.startswith(("84", "85", "72", "73", "39")):
        return "000", "000001", "Indústria", False, None
    return "000", "000001", "Comércio / Bens", False, None


def _infer_service_classification(nbs: str, desc: str) -> tuple[str, str, str]:
    clean = "".join(ch for ch in nbs if ch.isdigit())
    lower_desc = desc.lower()
    if clean in EDUCACAO_NBS or any(k in lower_desc for k in ("ensino", "educa", "curso", "mensalidade")):
        return "200", "200028", "Educação"
    if clean in SAUDE_NBS or any(k in lower_desc for k in ("saude", "saúde", "medic", "clínic", "clinic", "exame")):
        return "200", "200029", "Saúde"
    if clean.startswith("115") or any(k in lower_desc for k in ("software", "saas", "ti", "nuvem", "dados", "sistema")):
        return "000", "000001", "Software / TI"
    return "000", "000001", "Serviços"


def _parse_nfe_root(root: etree._Element, filename: str, default_year: int) -> list[BatchItemInput]:
    inf_nfe = _find_descendant(root, "infNFe")
    if inf_nfe is None:
        raise ValueError(f"XML '{filename}' não contém elemento <infNFe> válido.")

    ide = _find_first(inf_nfe, "ide")
    emit = _find_first(inf_nfe, "emit")

    modelo = _text(ide, "mod", default="55")
    if modelo not in {"55", "65"}:
        modelo = "55"
    numero_nf = _text(ide, "nNF", default="0001")
    serie = _text(ide, "serie", default="1")
    dh_emi = _text(ide, "dhEmi", default="") or _text(ide, "dEmi", default="")
    ano = _extract_year(dh_emi, default_year)
    municipio = _text(ide, "cMunFG", default="3550308")

    uf = _text(emit, "enderEmit", "UF", default="") or IBGE_UF_MAP.get(municipio[:2], "SP")
    crt_raw = _text(emit, "CRT", default="3")
    crt = int(crt_raw) if crt_raw.isdigit() else 3
    regime = "simples_nacional" if crt in (1, 2) else "regime_geral"
    c_ativ_sn = "ANEXO_I" if regime == "simples_nacional" else None

    doc_label = f"{'NFCe' if modelo == '65' else 'NFe'}-{serie}-{numero_nf}"

    dets = _find_all_children(inf_nfe, "det")
    if not dets:
        raise ValueError(f"XML NF-e/NFC-e '{filename}' não possui itens <det>.")

    items: list[BatchItemInput] = []
    for idx, det in enumerate(dets, start=1):
        n_item_attr = det.attrib.get("nItem", str(idx))
        n_item = int(n_item_attr) if n_item_attr.isdigit() else idx

        prod = _find_first(det, "prod")
        imposto = _find_first(det, "imposto")

        x_prod = _text(prod, "xProd", default=f"Item {n_item}")
        ncm = "".join(ch for ch in _text(prod, "NCM", default="") if ch.isdigit()) or None
        unidade = _text(prod, "uCom", default="UN")
        q_com = _float_text(prod, "qCom", default=1.0) or 1.0
        v_prod = _float_text(prod, "vProd", default=0.0)
        v_frete = _float_text(prod, "vFrete", default=0.0)
        v_seg = _float_text(prod, "vSeg", default=0.0)
        v_outro = _float_text(prod, "vOutro", default=0.0)
        v_desc = _float_text(prod, "vDesc", default=0.0)

        base_calc = round(max(0.0, v_prod + v_frete + v_seg + v_outro - v_desc), 2)
        if base_calc == 0.0 and v_prod > 0:
            base_calc = round(v_prod, 2)

        # Classificação padrão inferida + sobrescrita se NT 2026.005 <IBSCBS> / <IS> existir
        cst, c_class_trib, setor, is_flag, aliq_is = _infer_goods_classification(ncm or "")

        ibscbs_node = _find_descendant(imposto, "IBSCBS")
        if ibscbs_node is not None:
            xml_cst = _text(ibscbs_node, "CST", default="")
            xml_cclass = _text(ibscbs_node, "cClassTrib", default="")
            if xml_cst:
                cst = xml_cst
            if xml_cclass:
                c_class_trib = xml_cclass
            v_bc_xml = _float_text(_find_descendant(ibscbs_node, "gIBSCBS"), "vBC", default=0.0)
            if v_bc_xml > 0:
                base_calc = round(v_bc_xml, 2)

        is_node = _find_descendant(imposto, "IS")
        if is_node is not None:
            is_flag = True
            p_is_xml = _float_text(is_node, "pIS", default=0.0)
            if p_is_xml > 0:
                aliq_is = p_is_xml

        # Tributos legados presentes no XML (ICMS, PIS, COFINS)
        icms_node = _find_descendant(imposto, "ICMS")
        pis_node = _find_descendant(imposto, "PIS")
        cofins_node = _find_descendant(imposto, "COFINS")

        v_icms = _float_text(_find_descendant(icms_node, "vICMS"), default=0.0)
        p_icms = _float_text(_find_descendant(icms_node, "pICMS"), default=0.0)
        v_pis = _float_text(_find_descendant(pis_node, "vPIS"), default=0.0)
        p_pis = _float_text(_find_descendant(pis_node, "pPIS"), default=0.0)
        v_cofins = _float_text(_find_descendant(cofins_node, "vCOFINS"), default=0.0)
        p_cofins = _float_text(_find_descendant(cofins_node, "pCOFINS"), default=0.0)

        aliq_icms_legado: float | None = None
        if p_icms > 0:
            aliq_icms_legado = round(p_icms, 4)
        elif v_icms > 0 and base_calc > 0:
            aliq_icms_legado = round((v_icms / base_calc) * 100.0, 4)

        aliq_pis_cofins_legado: float | None = None
        if (p_pis + p_cofins) > 0:
            aliq_pis_cofins_legado = round(p_pis + p_cofins, 4)
        elif (v_pis + v_cofins) > 0 and base_calc > 0:
            aliq_pis_cofins_legado = round(((v_pis + v_cofins) / base_calc) * 100.0, 4)

        items.append(
            BatchItemInput(
                item_id=f"{numero_nf}-{n_item}",
                documento=doc_label,
                tipo_documento=modelo,
                arquivo_origem=filename,
                numero_item=n_item,
                descricao=x_prod,
                natureza="bem",
                setor=setor,
                ncm=ncm,
                nbs=None,
                cst=cst,
                c_class_trib=c_class_trib,
                base_calculo=base_calc,
                quantidade=q_com,
                unidade=unidade,
                uf=uf,
                municipio=municipio,
                ano_fato_gerador=ano,
                imposto_seletivo=is_flag,
                aliquota_is=aliq_is,
                regime=regime,
                crt=crt,
                c_ativ_sn=c_ativ_sn,
                aliquota_icms_iss_legado=aliq_icms_legado,
                aliquota_pis_cofins_legado=aliq_pis_cofins_legado,
                valor_icms_iss_legado=round(v_icms, 2) if v_icms > 0 else None,
                valor_pis_cofins_legado=round(v_pis + v_cofins, 2) if (v_pis + v_cofins) > 0 else None,
            )
        )

    return items


def _parse_nfse_root(root: etree._Element, filename: str, default_year: int) -> list[BatchItemInput]:
    inf_nfse = _find_descendant(root, "infNFSe")
    if inf_nfse is None:
        inf_nfse = _find_descendant(root, "InfNfse")

    inf_dps = _find_descendant(root, "infDPS")
    if inf_dps is None:
        inf_dps = inf_nfse if inf_nfse is not None else root

    numero = (
        _text(_find_descendant(inf_nfse, "nNFSe"), default="")
        or _text(_find_descendant(inf_dps, "nDPS"), default="")
        or _text(_find_descendant(root, "Numero"), default="")
        or "0001"
    )
    dh_emi = (
        _text(_find_descendant(inf_dps, "dhEmi"), default="")
        or _text(_find_descendant(inf_nfse, "dhProc"), default="")
        or _text(_find_descendant(root, "DataEmissao"), default="")
    )
    ano = _extract_year(dh_emi, default_year)

    municipio = (
        _text(_find_descendant(inf_dps, "cLocEmi"), default="")
        or _text(_find_descendant(inf_nfse, "cLocIncid"), default="")
        or _text(_find_descendant(root, "CodigoMunicipio"), default="")
        or "3550308"
    )
    uf = (
        _text(_find_descendant(inf_dps, "UF"), default="")
        or IBGE_UF_MAP.get(municipio[:2], "SP")
    )

    op_simp_nac = _text(_find_descendant(inf_dps, "opSimpNac"), default="1")
    is_simples = op_simp_nac == "3"
    regime = "simples_nacional" if is_simples else "regime_geral"
    crt = 1 if is_simples else 3
    c_ativ_sn = "ANEXO_III" if is_simples else None

    c_nbs = (
        _text(_find_descendant(inf_dps, "cNBS"), default="")
        or _text(_find_descendant(root, "CodigoNbs"), default="")
    )
    c_nbs_clean = "".join(ch for ch in c_nbs if ch.isdigit()) or None

    desc = (
        _text(_find_descendant(inf_dps, "xDescServ"), default="")
        or _text(_find_descendant(root, "Discriminacao"), default="")
        or "Prestação de Serviços (NFS-e)"
    )

    v_serv = (
        _float_text(_find_descendant(inf_dps, "vServ"), default=0.0)
        or _float_text(_find_descendant(inf_nfse, "vLiq"), default=0.0)
        or _float_text(_find_descendant(root, "ValorServicos"), default=0.0)
    )
    p_iss = (
        _float_text(_find_descendant(inf_dps, "pAliq"), default=0.0)
        or _float_text(_find_descendant(inf_nfse, "pAliqAplic"), default=0.0)
        or _float_text(_find_descendant(root, "Aliquota"), default=0.0)
    )
    # Em ABRASF alíquota pode vir como 0.05 (5%)
    if 0 < p_iss < 1.0:
        p_iss = round(p_iss * 100.0, 4)

    cst, c_class_trib, setor = _infer_service_classification(c_nbs_clean or "", desc)

    ibscbs_node = _find_descendant(root, "IBSCBS")
    if ibscbs_node is not None:
        xml_cst = _text(ibscbs_node, "CST", default="")
        xml_cclass = _text(ibscbs_node, "cClassTrib", default="")
        if xml_cst:
            cst = xml_cst
        if xml_cclass:
            c_class_trib = xml_cclass

    return [
        BatchItemInput(
            item_id=f"NFSe-{numero}-1",
            documento=f"NFSe-{numero}",
            tipo_documento="91",
            arquivo_origem=filename,
            numero_item=1,
            descricao=desc,
            natureza="servico",
            setor=setor,
            ncm=None,
            nbs=c_nbs_clean,
            cst=cst,
            c_class_trib=c_class_trib,
            base_calculo=round(v_serv, 2),
            quantidade=1.0,
            unidade="SV",
            uf=uf,
            municipio=municipio,
            ano_fato_gerador=ano,
            imposto_seletivo=False,
            aliquota_is=None,
            regime=regime,
            crt=crt,
            c_ativ_sn=c_ativ_sn,
            aliquota_icms_iss_legado=round(p_iss, 4) if p_iss > 0 else 5.0,
        )
    ]


def parse_xml_bytes(
    content: bytes,
    filename: str = "documento.xml",
    default_year: int = 2027,
) -> list[BatchItemInput]:
    """Faz parse de um XML brasileiro (NF-e 55, NFC-e 65 ou NFS-e 91) de forma namespace-aware."""
    if not content or not content.strip():
        raise ValueError(f"Arquivo XML '{filename}' está vazio.")

    try:
        root = etree.fromstring(content, parser=_secure_xml_parser())
    except etree.XMLSyntaxError as exc:
        raise ValueError(f"XML malformado em '{filename}': {exc}") from exc

    root_local = _local(root.tag)
    ns_uri = root.tag.split("}", 1)[0].lstrip("{") if "}" in root.tag else ""

    # Detecta NF-e / NFC-e
    if (
        ns_uri == NFE_NS
        or root_local in {"nfeProc", "NFe", "infNFe"}
        or _find_descendant(root, "infNFe") is not None
    ):
        return _parse_nfe_root(root, filename=filename, default_year=default_year)

    # Detecta NFS-e Nacional ou ABRASF
    if (
        ns_uri == NFSE_NS
        or root_local in {"NFSe", "DPS", "CompNfse", "Nfse"}
        or _find_descendant(root, "infNFSe") is not None
        or _find_descendant(root, "infDPS") is not None
        or _find_descendant(root, "InfNfse") is not None
    ):
        return _parse_nfse_root(root, filename=filename, default_year=default_year)

    raise ValueError(
        f"Estrutura XML não reconhecida em '{filename}' (raiz <{root_local}>). "
        "Esperado NF-e (55), NFC-e (65) ou NFS-e Nacional (91)."
    )


def parse_zip_bytes(
    content: bytes,
    filename: str = "lote.zip",
    default_year: int = 2027,
) -> list[BatchItemInput]:
    """Extrai em memória e faz parse de todos os XMLs fiscais contidos em um arquivo .zip."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(content))
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Arquivo ZIP inválido ou corrompido: '{filename}'") from exc

    items: list[BatchItemInput] = []
    total_bytes = 0
    xml_count = 0

    with zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            member_name = info.filename
            if "__MACOSX" in member_name or Path(member_name).name.startswith("."):
                continue
            if not member_name.lower().endswith(".xml"):
                continue

            total_bytes += info.file_size
            if total_bytes > MAX_ZIP_TOTAL_UNCOMPRESSED:
                raise ValueError(
                    f"Arquivo ZIP '{filename}' excede o limite de segurança de 50 MB descompactados."
                )

            xml_bytes = zf.read(info)
            parsed = parse_xml_bytes(
                xml_bytes,
                filename=Path(member_name).name,
                default_year=default_year,
            )
            items.extend(parsed)
            xml_count += 1

    if xml_count == 0 or not items:
        raise ValueError(f"Nenhum arquivo XML fiscal válido encontrado dentro de '{filename}'.")

    for idx, item in enumerate(items, start=1):
        item.item_id = str(idx)
    return items


def parse_xml_file(path: Path, default_year: int = 2027) -> list[BatchItemInput]:
    """Lê um arquivo .xml ou .zip do disco e retorna a lista de BatchItemInput."""
    raw = path.read_bytes()
    if path.suffix.lower() == ".zip":
        return parse_zip_bytes(raw, filename=path.name, default_year=default_year)
    return parse_xml_bytes(raw, filename=path.name, default_year=default_year)
