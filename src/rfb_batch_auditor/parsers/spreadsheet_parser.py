"""Parser flexível de planilhas CSV (UTF-8/Latin-1, auto-delimitador) e XLSX (openpyxl)."""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from rfb_batch_auditor.models import BatchItemInput

# Mapeamento de aliases normalizados -> campo canônico
COLUMN_ALIASES: dict[str, set[str]] = {
    "documento": {"documento", "doc", "nota", "nf", "nfe", "nfse", "numero_doc", "numero_documento", "chave"},
    "tipo_documento": {"tipo_documento", "tpdoc", "tp_doc", "modelo", "mod", "tipo_doc"},
    "numero_item": {"numero_item", "item", "nitem", "n_item", "numero", "seq", "sequencia"},
    "descricao": {"descricao", "descricao_item", "xprod", "produto", "servico", "item_descricao", "nome"},
    "natureza": {"natureza", "tipo", "tipo_operacao", "natureza_operacao", "bem_servico"},
    "setor": {"setor", "segmento", "categoria", "grupo"},
    "ncm": {"ncm", "codigo_ncm", "cod_ncm"},
    "nbs": {"nbs", "codigo_nbs", "cod_nbs", "cnbs"},
    "cst": {"cst", "cst_ibs_cbs", "cst_ibs", "cst_cbs"},
    "c_class_trib": {"cclasstrib", "c_class_trib", "classificacao_tributaria", "classtrib", "class_trib"},
    "base_calculo": {"base_calculo", "base", "valor", "vprod", "vbc", "valor_operacao", "valor_total", "valor_base"},
    "quantidade": {"quantidade", "qtd", "qtde", "qcom"},
    "unidade": {"unidade", "un", "ucom", "medida"},
    "uf": {"uf", "estado", "sigla_uf"},
    "municipio": {"municipio", "cmun", "codigo_municipio", "cod_municipio", "ibge"},
    "ano_fato_gerador": {"ano", "ano_fato_gerador", "exercicio", "ano_ref"},
    "imposto_seletivo": {
        "imposto_seletivo",
        "is",
        "sujeito_is",
        "incide_is",
        "incidencia_is",
        "incide_imposto_seletivo",
        "seletivo",
    },
    "aliquota_is": {"aliquota_is", "aliq_is", "pis_seletivo", "taxa_is"},
    "aliquota_cbs_plena": {"aliquota_cbs", "aliq_cbs", "aliquota_cbs_plena", "pcbs"},
    "aliquota_ibs_uf_plena": {"aliquota_ibs_uf", "aliq_ibs_uf", "aliquota_ibs_uf_plena", "pibsuf"},
    "aliquota_ibs_mun_plena": {"aliquota_ibs_mun", "aliq_ibs_mun", "aliquota_ibs_mun_plena", "pibsmun"},
    "regime": {"regime", "regime_tributario", "tributacao"},
    "crt": {"crt", "codigo_regime_tributario"},
    "c_ativ_sn": {"cativsn", "c_ativ_sn", "anexo_sn", "anexo_simples", "atividade_simples", "anexo"},
    "fator_r": {"fator_r", "fatorr", "fator_r_pct"},
    "impedimento_sublimite": {"impedimento_sublimite", "sublimite", "excesso_sublimite"},
    "aliquota_pis_cofins_legado": {"aliquota_pis_cofins", "aliq_pis_cofins", "pis_cofins_pct", "aliquota_pis_cofins_legado"},
    "aliquota_icms_iss_legado": {"aliquota_icms_iss", "aliq_icms_iss", "aliq_icms", "aliq_iss", "icms_iss_pct", "aliquota_icms_iss_legado"},
}

ALIAS_TO_FIELD: dict[str, str] = {
    alias: field for field, aliases in COLUMN_ALIASES.items() for alias in aliases
}


def _normalize_header(raw: Any) -> str:
    text = str(raw or "").strip()
    nfkd = unicodedata.normalize("NFKD", text)
    no_accents = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", no_accents).strip("_").lower()
    return cleaned


def _decode_csv_bytes(content: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return content.decode(enc)
        except UnicodeDecodeError:
            continue
    return content.decode("latin-1", errors="replace")


def _detect_delimiter(text: str) -> str:
    sample_lines = [line for line in text.splitlines()[:10] if line.strip()]
    if not sample_lines:
        return ";"

    header = sample_lines[0]
    # Testa candidatos comuns priorizando consistência entre linhas
    candidates = [";", ",", "\t", "|"]
    best_delim = ","
    best_score = -1
    for delim in candidates:
        counts = [line.count(delim) for line in sample_lines[:5]]
        if counts[0] == 0:
            continue
        consistent = sum(1 for c in counts if c == counts[0])
        score = counts[0] * 10 + consistent * 5
        if score > best_score:
            best_score = score
            best_delim = delim

    if best_score > 0:
        return best_delim

    try:
        dialect = csv.Sniffer().sniff("\n".join(sample_lines), delimiters=";,\t|")
        return dialect.delimiter
    except csv.Error:
        return ";" if ";" in header else ","


def _parse_float(value: Any, default: float | None = None) -> float | None:
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return default
    text = text.replace("R$", "").replace("%", "").replace(" ", "").strip()
    if not text:
        return default

    # Formato brasileiro: 1.234,56 -> 1234.56
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")

    try:
        return float(text)
    except ValueError:
        return default


def _parse_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = _normalize_header(str(value))
    if text in {"1", "true", "sim", "s", "yes", "y", "verdadeiro", "x"}:
        return True
    if text in {"0", "false", "nao", "n", "no", "falso", ""}:
        return False
    return default


def _clean_code(value: Any, pad_length: int | None = None) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        text = str(int(value))
    else:
        text = str(value).strip()
    if not text or text.lower() in {"none", "null", "nan", "-"}:
        return None
    digits = re.sub(r"[^0-9]", "", text)
    if digits and pad_length and len(digits) < pad_length:
        return digits.zfill(pad_length)
    return digits or text


def _map_row_to_item(
    row: dict[str, Any],
    row_index: int,
    filename: str,
    default_year: int,
    default_regime: str,
) -> BatchItemInput | None:
    # Ignora linhas completamente vazias
    if not any(v is not None and str(v).strip() != "" for v in row.values()):
        return None

    mapped: dict[str, Any] = {}
    for raw_key, val in row.items():
        norm = _normalize_header(raw_key)
        canonical = ALIAS_TO_FIELD.get(norm)
        if canonical and canonical not in mapped:
            mapped[canonical] = val

    ncm = _clean_code(mapped.get("ncm"), pad_length=8) if mapped.get("ncm") not in (None, "") else None
    nbs = _clean_code(mapped.get("nbs"), pad_length=9) if mapped.get("nbs") not in (None, "") else None

    raw_tipo_doc = str(mapped.get("tipo_documento") or "").strip()
    raw_natureza = _normalize_header(mapped.get("natureza") or "")

    if raw_natureza in {"servico", "servicos", "service", "sv"}:
        natureza = "servico"
    elif raw_natureza in {"bem", "bens", "produto", "mercadoria", "goods"}:
        natureza = "bem"
    elif raw_tipo_doc == "91" or (nbs and not ncm):
        natureza = "servico"
    else:
        natureza = "bem"

    tipo_doc = raw_tipo_doc if raw_tipo_doc in {"55", "65", "91"} else ("91" if natureza == "servico" else "55")

    raw_regime = _normalize_header(mapped.get("regime") or default_regime)
    if "simples" in raw_regime or raw_regime in {"sn", "mei"}:
        regime = "simples_nacional"
    else:
        regime = "regime_geral"

    raw_crt = _parse_float(mapped.get("crt"))
    if raw_crt is not None:
        crt = int(raw_crt)
    else:
        crt = 1 if regime == "simples_nacional" else 3

    c_ativ_raw = mapped.get("c_ativ_sn")
    c_ativ_sn = str(c_ativ_raw).strip() if c_ativ_raw not in (None, "") else None
    if isinstance(c_ativ_raw, float) and c_ativ_raw.is_integer():
        c_ativ_sn = str(int(c_ativ_raw))

    cst_raw = _clean_code(mapped.get("cst"), pad_length=3) or "000"
    cclass_raw = _clean_code(mapped.get("c_class_trib"), pad_length=6) or "000001"

    base_calc = _parse_float(mapped.get("base_calculo"), default=0.0) or 0.0
    quantidade = _parse_float(mapped.get("quantidade"), default=1.0) or 1.0

    ano_val = _parse_float(mapped.get("ano_fato_gerador"))
    ano = int(ano_val) if ano_val and 2026 <= int(ano_val) <= 2035 else default_year

    numero_item_val = _parse_float(mapped.get("numero_item"))
    numero_item = max(1, int(numero_item_val)) if numero_item_val else row_index

    documento = str(mapped.get("documento") or f"LOTE-{row_index:04d}").strip()
    descricao = str(mapped.get("descricao") or f"Operação #{row_index}").strip()
    setor = str(mapped.get("setor") or ("Serviços" if natureza == "servico" else "Geral")).strip()
    uf = str(mapped.get("uf") or "SP").strip().upper()[:2] or "SP"
    municipio = _clean_code(mapped.get("municipio")) or "3550308"
    unidade = str(mapped.get("unidade") or ("SV" if natureza == "servico" else "UN")).strip()

    is_flag = _parse_bool(mapped.get("imposto_seletivo"), default=False)
    aliq_is = _parse_float(mapped.get("aliquota_is"), default=None)
    if aliq_is is not None and aliq_is > 0:
        is_flag = True

    fator_r = _parse_float(mapped.get("fator_r"), default=None)
    impedimento_sub = _parse_bool(mapped.get("impedimento_sublimite"), default=False)

    aliq_cbs = _parse_float(mapped.get("aliquota_cbs_plena"), default=8.80) or 8.80
    aliq_ibs_uf = _parse_float(mapped.get("aliquota_ibs_uf_plena"), default=11.10) or 11.10
    aliq_ibs_mun = _parse_float(mapped.get("aliquota_ibs_mun_plena"), default=6.60) or 6.60

    aliq_pis_cofins = _parse_float(mapped.get("aliquota_pis_cofins_legado"), default=None)
    aliq_icms_iss = _parse_float(mapped.get("aliquota_icms_iss_legado"), default=None)

    return BatchItemInput(
        item_id=str(row_index),
        documento=documento,
        tipo_documento=tipo_doc,
        arquivo_origem=filename,
        numero_item=numero_item,
        descricao=descricao,
        natureza=natureza,
        setor=setor,
        ncm=ncm,
        nbs=nbs,
        cst=cst_raw,
        c_class_trib=cclass_raw,
        base_calculo=round(base_calc, 2),
        quantidade=quantidade,
        unidade=unidade,
        uf=uf,
        municipio=municipio,
        ano_fato_gerador=ano,
        imposto_seletivo=is_flag,
        aliquota_is=aliq_is,
        aliquota_cbs_plena=aliq_cbs,
        aliquota_ibs_uf_plena=aliq_ibs_uf,
        aliquota_ibs_mun_plena=aliq_ibs_mun,
        regime=regime,
        crt=crt,
        c_ativ_sn=c_ativ_sn,
        fator_r=fator_r,
        impedimento_sublimite=impedimento_sub,
        aliquota_pis_cofins_legado=aliq_pis_cofins,
        aliquota_icms_iss_legado=aliq_icms_iss,
    )


def parse_csv_bytes(
    content: bytes,
    filename: str = "lote.csv",
    default_year: int = 2027,
    default_regime: str = "regime_geral",
) -> list[BatchItemInput]:
    """Lê um arquivo CSV com detecção automática de encoding (UTF-8/Latin-1) e delimitador."""
    if not content or not content.strip():
        raise ValueError(f"Arquivo CSV '{filename}' está vazio.")

    text = _decode_csv_bytes(content)
    delim = _detect_delimiter(text)

    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    if not reader.fieldnames:
        raise ValueError(f"CSV '{filename}' não possui cabeçalho de colunas.")

    items: list[BatchItemInput] = []
    for idx, row in enumerate(reader, start=1):
        item = _map_row_to_item(
            row=row,
            row_index=idx,
            filename=filename,
            default_year=default_year,
            default_regime=default_regime,
        )
        if item is not None:
            items.append(item)

    if not items:
        raise ValueError(f"CSV '{filename}' não contém registros válidos.")
    return items


def parse_xlsx_bytes(
    content: bytes,
    filename: str = "lote.xlsx",
    default_year: int = 2027,
    default_regime: str = "regime_geral",
) -> list[BatchItemInput]:
    """Lê uma planilha Excel (.xlsx) via openpyxl com suporte a cabeçalhos PT-BR e técnicos."""
    if not content:
        raise ValueError(f"Arquivo XLSX '{filename}' está vazio.")

    try:
        wb = load_workbook(io.BytesIO(content), data_only=True, read_only=True)
    except Exception as exc:
        raise ValueError(f"Não foi possível abrir a planilha XLSX '{filename}': {exc}") from exc

    try:
        # Escolhe aba preferencial ou ativa
        sheet = wb.active
        for preferred in ("Operacoes", "Operações", "Lote", "Itens"):
            if preferred in wb.sheetnames:
                sheet = wb[preferred]
                break

        rows_iter = sheet.iter_rows(values_only=True)
        headers: list[str] | None = None
        items: list[BatchItemInput] = []
        row_counter = 0

        for raw_row in rows_iter:
            if not any(cell is not None and str(cell).strip() != "" for cell in raw_row):
                continue
            if headers is None:
                headers = [str(cell).strip() if cell is not None else f"col_{i}" for i, cell in enumerate(raw_row)]
                continue

            row_counter += 1
            row_dict = {
                headers[i]: raw_row[i] if i < len(raw_row) else None
                for i in range(len(headers))
            }
            item = _map_row_to_item(
                row=row_dict,
                row_index=row_counter,
                filename=filename,
                default_year=default_year,
                default_regime=default_regime,
            )
            if item is not None:
                items.append(item)
    finally:
        wb.close()

    if not items:
        raise ValueError(f"Planilha XLSX '{filename}' não contém registros válidos.")
    return items


def parse_spreadsheet_file(
    path: Path,
    default_year: int = 2027,
    default_regime: str = "regime_geral",
) -> list[BatchItemInput]:
    raw = path.read_bytes()
    if path.suffix.lower() == ".xlsx":
        return parse_xlsx_bytes(raw, filename=path.name, default_year=default_year, default_regime=default_regime)
    return parse_csv_bytes(raw, filename=path.name, default_year=default_year, default_regime=default_regime)
