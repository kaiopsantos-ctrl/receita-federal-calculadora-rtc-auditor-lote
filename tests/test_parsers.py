"""Testes dos parsers XML (NF-e 55, NFC-e 65, NFS-e 91, ZIP) e planilhas (CSV/XLSX)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest

from rfb_batch_auditor.parsers import (
    parse_csv_bytes,
    parse_uploaded_bytes,
    parse_xlsx_bytes,
    parse_xml_bytes,
    parse_zip_bytes,
)


def test_parse_nfe_55_xml_sample(samples_dir: Path) -> None:
    raw = (samples_dir / "nfe_exemplo_55.xml").read_bytes()
    items = parse_xml_bytes(raw, filename="nfe_exemplo_55.xml")

    assert len(items) == 4
    assert all(it.tipo_documento == "55" for it in items)
    assert all(it.natureza == "bem" for it in items)

    # Item 1: Arroz Cesta Básica (vProd 33000 + vFrete 500 = 33500)
    assert items[0].ncm == "10063021"
    assert items[0].c_class_trib == "200003"
    assert items[0].base_calculo == 33500.0
    assert items[0].aliquota_icms_iss_legado == 7.0

    # Item 2: Cerveja com IS
    assert items[1].ncm == "22030000"
    assert items[1].imposto_seletivo is True
    assert items[1].aliquota_is == 14.0
    assert items[1].aliquota_pis_cofins_legado == 9.25

    # Item 4: Medicamento -60%
    assert items[3].ncm == "30049099"
    assert items[3].c_class_trib == "200031"


def test_parse_nfce_65_xml() -> None:
    nfce_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <NFe xmlns="http://www.portalfiscal.inf.br/nfe">
      <infNFe versao="4.00">
        <ide><mod>65</mod><serie>2</serie><nNF>991</nNF><dhEmi>2027-05-01T10:00:00-03:00</dhEmi><cMunFG>3304557</cMunFG></ide>
        <emit><CRT>1</CRT><enderEmit><UF>RJ</UF></enderEmit></emit>
        <det nItem="1">
          <prod><xProd>Cafe Torrado 500g</xProd><NCM>09012100</NCM><uCom>UN</uCom><qCom>10</qCom><vProd>250.00</vProd></prod>
          <imposto><ICMS><ICMSSN102><orig>0</orig><CSOSN>102</CSOSN></ICMSSN102></ICMS></imposto>
        </det>
      </infNFe>
    </NFe>
    """
    items = parse_xml_bytes(nfce_xml, filename="nfce_65.xml")
    assert len(items) == 1
    assert items[0].tipo_documento == "65"
    assert items[0].uf == "RJ"
    assert items[0].regime == "simples_nacional"
    assert items[0].c_class_trib == "200003"  # Inferido pela NCM de cesta básica


def test_parse_nfse_91_xml_sample(samples_dir: Path) -> None:
    raw = (samples_dir / "nfse_exemplo_91.xml").read_bytes()
    items = parse_xml_bytes(raw, filename="nfse_exemplo_91.xml")

    assert len(items) == 1
    item = items[0]
    assert item.tipo_documento == "91"
    assert item.natureza == "servico"
    assert item.nbs == "115021000"
    assert item.base_calculo == 98500.0
    assert item.aliquota_icms_iss_legado == 5.0
    assert item.uf == "SP"


def test_parse_zip_archive_with_xmls(samples_dir: Path) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("nfe_exemplo_55.xml", (samples_dir / "nfe_exemplo_55.xml").read_bytes())
        zf.writestr("subpasta/nfse_exemplo_91.xml", (samples_dir / "nfse_exemplo_91.xml").read_bytes())
        zf.writestr("__MACOSX/._lixo.xml", b"not xml")

    items = parse_zip_bytes(buf.getvalue(), filename="lote_xmls.zip")
    assert len(items) == 5  # 4 da NF-e + 1 da NFS-e
    modelos = {it.tipo_documento for it in items}
    assert modelos == {"55", "91"}


def test_parse_csv_sample_12_items(samples_dir: Path) -> None:
    raw = (samples_dir / "lote_operacoes_2027.csv").read_bytes()
    items = parse_csv_bytes(raw, filename="lote_operacoes_2027.csv")

    assert len(items) == 12
    assert items[0].ncm == "10063021"
    assert items[2].imposto_seletivo is True
    assert items[2].aliquota_is == 14.0
    assert items[10].ncm == "02013000"
    assert items[10].c_class_trib == "200035"
    assert items[11].c_ativ_sn == "9999"


def test_parse_csv_latin1_and_ptbr_aliases() -> None:
    csv_text = (
        "Nota,Descrição,Código NCM,Valor Operação,Classificação Tributária,Incidência IS\n"
        "NF-88,Aço Laminado Especial,72083910,\"R$ 12.345,67\",000001,Não\n"
        "NF-89,Cerveja Artesanal IPA,22030000,\"R$ 4.500,00\",000001,Sim\n"
    ).encode("latin-1")

    items = parse_csv_bytes(csv_text, filename="planilha_latin1.csv")
    assert len(items) == 2
    assert items[0].documento == "NF-88"
    assert items[0].descricao == "Aço Laminado Especial"
    assert items[0].base_calculo == 12345.67
    assert items[1].ncm == "22030000"
    assert items[1].imposto_seletivo is True


def test_parse_xlsx_sample_matches_csv(samples_dir: Path) -> None:
    csv_items = parse_csv_bytes((samples_dir / "lote_operacoes_2027.csv").read_bytes())
    xlsx_items = parse_xlsx_bytes((samples_dir / "lote_operacoes_2027.xlsx").read_bytes())

    assert len(xlsx_items) == len(csv_items) == 12
    for c_it, x_it in zip(csv_items, xlsx_items):
        assert x_it.documento == c_it.documento
        assert x_it.base_calculo == c_it.base_calculo
        assert x_it.ncm == c_it.ncm
        assert x_it.nbs == c_it.nbs
        assert x_it.c_class_trib == c_it.c_class_trib
        assert x_it.c_ativ_sn == c_it.c_ativ_sn


def test_invalid_xml_and_unsupported_extension() -> None:
    with pytest.raises(ValueError, match="XML malformado"):
        parse_xml_bytes(b"<NFe><quebrado>", filename="bad.xml")

    with pytest.raises(ValueError, match="Formato não suportado"):
        parse_uploaded_bytes(b"abc", filename="documento.docx")
