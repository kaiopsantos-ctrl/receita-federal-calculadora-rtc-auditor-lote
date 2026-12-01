"""Parsers de documentos fiscais brasileiros (XML NF-e/NFC-e/NFS-e, ZIP, CSV, XLSX)."""

from __future__ import annotations

from pathlib import Path

from rfb_batch_auditor.models import BatchItemInput
from rfb_batch_auditor.parsers.spreadsheet_parser import (
    parse_csv_bytes,
    parse_spreadsheet_file,
    parse_xlsx_bytes,
)
from rfb_batch_auditor.parsers.xml_parser import (
    parse_xml_bytes,
    parse_xml_file,
    parse_zip_bytes,
)


def parse_uploaded_bytes(
    content: bytes,
    filename: str,
    default_year: int = 2027,
    default_regime: str = "regime_geral",
) -> list[BatchItemInput]:
    """Despacha o arquivo enviado para o parser adequado com base na extensão."""
    lower = filename.lower()
    if lower.endswith(".xml"):
        return parse_xml_bytes(content, filename=filename, default_year=default_year)
    if lower.endswith(".zip"):
        return parse_zip_bytes(content, filename=filename, default_year=default_year)
    if lower.endswith((".csv", ".txt")):
        return parse_csv_bytes(
            content,
            filename=filename,
            default_year=default_year,
            default_regime=default_regime,
        )
    if lower.endswith(".xlsx"):
        return parse_xlsx_bytes(
            content,
            filename=filename,
            default_year=default_year,
            default_regime=default_regime,
        )
    raise ValueError(
        f"Formato não suportado para '{filename}'. "
        "Envie arquivos .xml (NF-e/NFC-e/NFS-e), .zip, .csv ou .xlsx."
    )


def parse_input_path(
    path: Path,
    default_year: int = 2027,
    default_regime: str = "regime_geral",
) -> list[BatchItemInput]:
    """Carrega itens fiscais de um arquivo local (.xml, .zip, .csv, .xlsx) ou diretório."""
    if not path.exists():
        raise FileNotFoundError(f"Arquivo ou diretório não encontrado: {path}")

    if path.is_dir():
        items: list[BatchItemInput] = []
        for file_path in sorted(path.iterdir()):
            if file_path.is_file() and file_path.suffix.lower() in {".xml", ".zip", ".csv", ".xlsx"}:
                items.extend(
                    parse_uploaded_bytes(
                        file_path.read_bytes(),
                        filename=file_path.name,
                        default_year=default_year,
                        default_regime=default_regime,
                    )
                )
        if not items:
            raise ValueError(f"Nenhum documento fiscal válido encontrado em {path}")
        return _reindex_items(items)

    return parse_uploaded_bytes(
        path.read_bytes(),
        filename=path.name,
        default_year=default_year,
        default_regime=default_regime,
    )


def _reindex_items(items: list[BatchItemInput]) -> list[BatchItemInput]:
    for idx, item in enumerate(items, start=1):
        item.item_id = str(idx)
    return items


__all__ = [
    "parse_csv_bytes",
    "parse_input_path",
    "parse_spreadsheet_file",
    "parse_uploaded_bytes",
    "parse_xlsx_bytes",
    "parse_xml_bytes",
    "parse_xml_file",
    "parse_zip_bytes",
]
