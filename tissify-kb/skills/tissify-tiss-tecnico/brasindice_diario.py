"""Brasíndice diário — rotina da Tissify para manter a tabela Brasíndice sempre na última edição.

=====================================================================================
LEIA ANTES (o que este arquivo faz e o que ele NÃO faz)
=====================================================================================
O Brasíndice não muda todo dia: ele sai por EDIÇÃO (cada edição tem número e data).
"Atualizado diariamente" aqui significa: TODO DIA a rotina verifica se chegou edição
nova; se chegou, importa, guarda o histórico (nunca sobrescreve) e gera o relatório do
que mudou. Se ficar muitos dias sem edição nova, ela avisa.

Fontes de arquivo (escolha uma em BRASINDICE_FONTE):
  - "pasta"  (PADRÃO, recomendado): você coloca o arquivo da edição (CSV, TXT, XLSX ou
    ZIP), recebido pelo canal oficial da sua assinatura, numa pasta de entrada. A rotina
    importa sozinha o que for novo.
  - "portal" (OPCIONAL): baixa do portal com login automático (Playwright), como o Load
    Center faz. SÓ USE se o contrato da sua assinatura permitir download automatizado.
    Os seletores da página não estão neste arquivo porque não tenho acesso ao portal:
    grave-os uma vez com `playwright codegen <url do portal>` e cole em
    brasindice_config.json (modelo no final deste arquivo).

O que NÃO fazer:
  - Não publicar a tabela (nem em repositório público, nem para cliente). Brasíndice é
    conteúdo licenciado. A Tissify usa internamente para conferir guias.
  - Não usar o Load Center ou o código dele: licença proprietária, proíbe engenharia
    reversa e redistribuição.

Layouts reconhecidos:
  1. EXPORTAÇÃO DO PROGRAMA BRASÍNDICE (reconhecido sozinho): TXT em ISO-8859-1, sem
     cabeçalho, campos entre aspas separados por "," — 15 ou 16 campos:
       0 cód. laboratório | 1 laboratório | 2 cód. medicamento | 3 medicamento |
       4 cód. apresentação | 5 apresentação | 6 preço da embalagem | 7 qtde (fração) |
       8 tipo de preço (PMC/PFB) | 9 preço unitário (fração) | 10 edição | 11 IPI |
       12 portaria PIS/COFINS (S/N) | [13 EAN, só no de 16 campos] | cód. Brasíndice TISS
       (10 díg.) | código TUSS (8 díg.)
     O programa exporta 4 arquivos por edição: PMC, PFB, Solução e Material. A rotina
     junta todos na mesma edição (o PMC e o PF do mesmo item ficam na mesma linha).
     Layout tirado do projeto brasindice-robot (Tiago D. Teixeira, MIT, 2020-2021).
     Confirme com uma exportação atual: o layout pode ter mudado desde então.
  2. CSV/XLSX COM CABEÇALHO: colunas reconhecidas por SINÔNIMO (inclui os nomes das
     colunas do banco Firebird do Brasíndice, como BRAPREEAN e TUSS).
  3. TXT DE LARGURA FIXA: informe as posições em "largura_fixa" no JSON.
Na primeira edição real, rode `python brasindice_diario.py inspecionar arquivo`.

Banco .GDB (Firebird): o portal do Brasíndice entregava a edição como banco Firebird
(arquivo "NNNc.GDB"), que o programa do Brasíndice abre. O comando `gdb-para-csv`
exporta as tabelas de preço desse banco para CSV, sem automatizar a tela do programa.
Ele precisa de `pip install firebird-driver` e da biblioteca cliente do Firebird, e NÃO
foi testado com um .GDB real.

=====================================================================================
COMO USAR
=====================================================================================
Requisitos: Python 3.10+. Opcionais: `pip install openpyxl` (XLSX) e
`pip install playwright && playwright install chromium` (modo portal).

  python brasindice_diario.py inspecionar caminho/do/arquivo.csv   # mostra colunas detectadas
  python brasindice_diario.py importar caminho/do/arquivo.csv --edicao 1247 --data 2026-12-01
  python brasindice_diario.py importar PMC_01122026.txt --data 2026-12-01   # edição lida do conteúdo
  python brasindice_diario.py rodar            # rotina diária (fonte da config)
  python brasindice_diario.py diff 1247        # mudanças da edição 1247 contra a anterior
  python brasindice_diario.py consultar 7891234567890 --data 2026-11-20   # EAN, TUSS ou código
  python brasindice_diario.py esperado 7891234567890 --data 2026-11-20 --tipo PMC --ajuste -15
  python brasindice_diario.py status           # última edição e alerta de atraso
  python brasindice_diario.py gdb-para-csv 1247c.GDB   # banco Firebird do portal -> CSV (não testado)

Agendar todo dia às 07:10:
  Linux/macOS (crontab -e):
    10 7 * * * cd /caminho/tissify && /usr/bin/python3 brasindice_diario.py rodar >> brasindice.log 2>&1
  Windows (Agendador de Tarefas, PowerShell como admin):
    schtasks /Create /SC DAILY /ST 07:10 /TN "Tissify Brasindice" /TR "py C:\\tissify\\brasindice_diario.py rodar"
  Não use GitHub Actions em repositório público: o banco com os preços ficaria exposto.

Saída do comando `rodar`, para monitorar:
  código 0 = ok (com ou sem edição nova)
  código 2 = atraso (nenhuma edição nova há mais de `alerta_dias_sem_edicao`)
  código 1 = erro
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import unicodedata
import zipfile
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

CONFIG_PADRAO = {
    "fonte": "pasta",
    "pasta_entrada": "brasindice/entrada",
    "pasta_processados": "brasindice/processados",
    "pasta_relatorios": "brasindice/relatorios",
    "banco": "brasindice/brasindice.sqlite",
    "alerta_dias_sem_edicao": 20,
    # regex para tirar número e data da edição do NOME do arquivo (ajuste ao seu padrão)
    "regex_edicao": r"(?:ed|edicao|edição)?[ _-]*(\d{3,5})",
    "regex_data": r"(?<!\d)(20\d{2})[-_.]?(\d{2})[-_.]?(\d{2})(?!\d)",
    # também aceita dia-mês-ano, como nos nomes do robô (PMC_05062020)
    "regex_data_dma": r"(?<!\d)(\d{2})[-_.]?(\d{2})[-_.]?(20\d{2})(?!\d)",
    # mapeamento manual: campo_tissify -> nome exato da coluna no arquivo (opcional)
    "colunas": {},
    # para TXT de largura fixa: [["campo", inicio, fim], ...] (posições a partir de 0)
    "largura_fixa": [],
    # preço gravado só com dígitos e centavos implícitos ("00015000" = 150,00): use 2
    "decimais_implicitos": 0,
    # modo portal (só se o contrato permitir). Grave os seletores com playwright codegen.
    "portal": {
        "url_login": "",
        "seletor_usuario": "",
        "seletor_senha": "",
        "seletor_entrar": "",
        "url_downloads": "",
        "seletor_link_edicao": "",  # use {edicao} onde entra o número da edição
        "seletor_numero_ultima_edicao": "",
    },
}

# Sinônimos de cabeçalho -> campo padronizado da Tissify.
SINONIMOS = {
    "codigo_laboratorio": ["cod lab", "codigo laboratorio", "cd laboratorio", "codlab", "brapreliabor", "braprelabor"],
    "laboratorio": ["laboratorio", "fabricante", "nome laboratorio", "bralabdescricao"],
    "codigo_item": ["cod item", "codigo item", "codigo medicamento", "cod medicamento", "coditem", "brapremedic"],
    "item": ["item", "medicamento", "nome item", "produto", "descricao item", "nome medicamento", "bramed descricao", "brameddescricao"],
    "codigo_apresentacao": ["cod apresentacao", "codigo apresentacao", "codapres", "brapreapre"],
    "apresentacao": ["apresentacao", "descricao apresentacao", "descricao", "braaprdescricao"],
    "ean": ["ean", "codigo barras", "cod barras", "gtin", "ean13", "braprean", "brapreean"],
    "tuss": ["tuss", "codigo tuss", "cod tuss", "codigo tiss"],
    "codigo_brasindice_tiss": ["codigo brasindice tiss", "brasindice tiss", "braprestiss", "cod brasindice"],
    "ipi": ["ipi", "brapreipi"],
    "portaria_piscofins": ["portaria", "pis cofins", "portaria pis cofins", "braprefortaria", "brapreportaria"],
    "pmc": ["pmc", "preco maximo consumidor", "preco consumidor", "preco pmc"],
    "pf": ["pf", "preco fabrica", "preco fabricante", "preco pf"],
    "fracao": ["fracao", "quantidade fracionada", "qtd fracao", "fracionamento", "qtde embalagem"],
    "preco_fracao": ["preco fracao", "valor fracao", "pmc fracao", "preco unitario"],
    "tipo": ["tipo", "generico", "tipo produto", "referencia", "brapretipo"],
    "aliquota_icms": ["icms", "aliquota", "aliquota icms"],
}
CAMPOS_PRECO = ("pmc", "pf", "preco_fracao", "preco_fracao_pmc", "preco_fracao_pf")


# ------------------------------------------------------------------ utilitários


def carregar_config(caminho: str | None) -> dict:
    cfg = json.loads(json.dumps(CONFIG_PADRAO))
    p = Path(caminho or os.environ.get("BRASINDICE_CONFIG", "brasindice_config.json"))
    if p.exists():
        dados = json.loads(p.read_text(encoding="utf-8"))
        for k, v in dados.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    if os.environ.get("BRASINDICE_FONTE"):
        cfg["fonte"] = os.environ["BRASINDICE_FONTE"]
    return cfg


def normalizar(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def centavos(bruto) -> int | None:
    if bruto is None:
        return None
    s = re.sub(r"[^\d,.\-]", "", str(bruto))
    if not s or s in "-.,":
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return int((Decimal(s) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except InvalidOperation:
        return None


def brl(c: int | None) -> str:
    if c is None:
        return "-"
    s = f"{abs(c) / 100:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return ("-R$ " if c < 0 else "R$ ") + s


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def decodificar(b: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("latin-1", errors="replace")


# ------------------------------------------------------------------ leitura do arquivo


def _bytes_do_arquivo(caminho: Path) -> list[tuple[str, bytes]]:
    """Devolve [(nome, bytes)]; abre ZIP (com limite de tamanho) e pega os arquivos de dados."""
    dados = caminho.read_bytes()
    if caminho.suffix.lower() != ".xlsx" and zipfile.is_zipfile(caminho):
        saida, total = [], 0
        with zipfile.ZipFile(caminho) as z:
            for info in z.infolist():
                if info.is_dir() or not info.filename.lower().endswith((".csv", ".txt", ".xlsx")):
                    continue
                total += info.file_size
                if total > 500 * 1024 * 1024:
                    raise ValueError("ZIP descompactado passa de 500 MB; recusado.")
                saida.append((Path(info.filename).name, z.read(info)))
        return saida
    return [(caminho.name, dados)]


def _linhas_tabulares(nome: str, dados: bytes, cfg: dict) -> tuple[list[str], list[list[str]]]:
    if nome.lower().endswith(".xlsx"):
        try:
            import openpyxl
        except ImportError as e:
            raise SystemExit("Para XLSX instale: pip install openpyxl") from e
        wb = openpyxl.load_workbook(io.BytesIO(dados), read_only=True, data_only=True)
        ws = wb.worksheets[0]
        linhas = [["" if v is None else str(v) for v in r] for r in ws.iter_rows(values_only=True)]
        linhas = [r for r in linhas if any(c.strip() for c in r)]
        return linhas[0], linhas[1:]
    texto = decodificar(dados)
    if cfg.get("largura_fixa"):
        layout = cfg["largura_fixa"]
        cab = [c for c, _, _ in layout]
        linhas = [[ln[i:f].strip() for _, i, f in layout] for ln in texto.splitlines() if ln.strip()]
        return cab, linhas
    amostra = "\n".join(texto.splitlines()[:20])
    try:
        delim = csv.Sniffer().sniff(amostra, delimiters=";,\t|").delimiter
    except csv.Error:
        delim = ";"
    rows = [r for r in csv.reader(io.StringIO(texto), delimiter=delim) if any(c.strip() for c in r)]
    return rows[0], rows[1:]


CAMPOS_EXPORTACAO_15 = ["codigo_laboratorio", "laboratorio", "codigo_item", "item", "codigo_apresentacao",
                        "apresentacao", "preco", "fracao", "tipo_preco", "preco_fracao", "edicao_item",
                        "ipi", "portaria_piscofins", "codigo_brasindice_tiss", "tuss"]
CAMPOS_EXPORTACAO_16 = CAMPOS_EXPORTACAO_15[:13] + ["ean"] + CAMPOS_EXPORTACAO_15[13:]


def eh_exportacao_brasindice(texto: str) -> bool:
    linhas = [ln for ln in texto.splitlines()[:5] if ln.strip()]
    if not linhas:
        return False
    for ln in linhas:
        partes = ln.strip().split('","')
        if not (ln.lstrip().startswith('"') and len(partes) in (15, 16)
                and partes[10].strip('"').strip().isdigit()):
            return False
    return True


def categoria_do_nome(nome: str) -> str:
    n = normalizar(nome)
    if "material" in n or n.startswith("mat"):
        return "material"
    if "solucao" in n or "solu" in n:
        return "solucao"
    return "medicamento"


def ler_exportacao_brasindice(texto: str, nome: str) -> list[dict]:
    regs = []
    cat = categoria_do_nome(nome)
    for ln in texto.splitlines():
        if not ln.strip():
            continue
        partes = [x.strip().strip('"').strip() for x in ln.strip().split('","')]
        campos = CAMPOS_EXPORTACAO_16 if len(partes) == 16 else CAMPOS_EXPORTACAO_15
        if len(partes) != len(campos):
            continue
        r = dict(zip(campos, partes))
        preco = centavos(r.pop("preco"))
        tipo = r.pop("tipo_preco").upper()
        r["pmc" if tipo.startswith("PMC") else "pf"] = preco
        frac = r.get("preco_fracao")
        r["preco_fracao_pmc" if tipo.startswith("PMC") else "preco_fracao_pf"] = centavos(frac)
        r.pop("preco_fracao", None)
        r["categoria"] = cat
        r["uso_restrito"] = "S" if "RESTRITO HOSP" in r.get("item", "").upper() else "N"
        regs.append(r)
    return regs


def mapear_colunas(cabecalho: list[str], cfg: dict) -> dict[str, int]:
    """campo_tissify -> índice da coluna. Mapeamento manual tem prioridade."""
    norm = [normalizar(c) for c in cabecalho]
    mapa: dict[str, int] = {}
    for campo, nome in (cfg.get("colunas") or {}).items():
        if normalizar(nome) in norm:
            mapa[campo] = norm.index(normalizar(nome))
    for campo, sins in SINONIMOS.items():
        if campo in mapa:
            continue
        # 1º: igual ao sinônimo; 2º: começa com o sinônimo (evita "pmc" casar com "preco pmc fracao")
        for regra in (lambda h, s: h == s, lambda h, s: h.startswith(s + " ") or h.endswith(" " + s)):
            idx = next((i for i, h in enumerate(norm) if i not in mapa.values()
                        and any(regra(h, s) for s in sins)), None)
            if idx is not None:
                mapa[campo] = idx
                break
    return mapa


def ler_edicao(caminho: Path, cfg: dict) -> tuple[list[dict], dict]:
    itens, info = [], {"arquivos": [], "mapa": {}, "edicoes_no_conteudo": set()}
    for nome, dados in _bytes_do_arquivo(caminho):
        if not nome.lower().endswith(".xlsx"):
            texto = decodificar(dados)
            if eh_exportacao_brasindice(texto):
                regs = ler_exportacao_brasindice(texto, nome)
                info["arquivos"].append(nome)
                info["mapa"][nome] = "layout de exportação do programa Brasíndice (sem cabeçalho)"
                for r in regs:
                    info["edicoes_no_conteudo"].add(r.get("edicao_item"))
                    r["chave"] = chave_item(r)
                    if r["chave"]:
                        itens.append(r)
                continue
        cab, linhas = _linhas_tabulares(nome, dados, cfg)
        mapa = mapear_colunas(cab, cfg)
        info["arquivos"].append(nome)
        info["mapa"][nome] = {k: cab[v] for k, v in mapa.items()}
        if not any(c in mapa for c in CAMPOS_PRECO):
            raise ValueError(f"{nome}: nenhuma coluna de preço reconhecida. Rode 'inspecionar' e "
                             f"preencha 'colunas' no brasindice_config.json. Cabeçalho: {cab[:15]}")
        for ln in linhas:
            reg = {c: (ln[i].strip() if i < len(ln) else "") for c, i in mapa.items()}
            dec = int(cfg.get("decimais_implicitos") or 0)
            for c in CAMPOS_PRECO:
                if c in reg:
                    bruto = reg[c]
                    if dec and bruto.isdigit():
                        reg[c] = int(bruto) * 100 // (10 ** dec)
                    else:
                        reg[c] = centavos(bruto)
            reg.setdefault("categoria", categoria_do_nome(nome))
            reg["chave"] = chave_item(reg)
            if reg["chave"]:
                itens.append(reg)
    if not info["arquivos"]:
        raise ValueError(f"{caminho.name}: nenhum arquivo de dados (.csv, .txt, .xlsx) encontrado.")
    return itens, info


def chave_item(r: dict) -> str:
    """Identificador estável do item entre edições."""
    if r.get("codigo_laboratorio") or r.get("codigo_item") or r.get("codigo_apresentacao"):
        return "|".join((r.get("codigo_laboratorio", ""), r.get("codigo_item", ""),
                         r.get("codigo_apresentacao", "")))
    return r.get("ean") or r.get("tuss") or ""


# ------------------------------------------------------------------ banco (histórico)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS edicao (
  numero INTEGER PRIMARY KEY,
  data_publicacao TEXT NOT NULL,
  itens INTEGER NOT NULL,
  importado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS arquivo (
  sha256 TEXT PRIMARY KEY,
  edicao INTEGER NOT NULL REFERENCES edicao(numero),
  nome TEXT NOT NULL,
  linhas INTEGER NOT NULL,
  importado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS preco (
  edicao INTEGER NOT NULL REFERENCES edicao(numero),
  chave TEXT NOT NULL,
  categoria TEXT, codigo_laboratorio TEXT, laboratorio TEXT, codigo_item TEXT, item TEXT,
  codigo_apresentacao TEXT, apresentacao TEXT, ean TEXT, tuss TEXT, codigo_brasindice_tiss TEXT,
  tipo TEXT, fracao TEXT, aliquota_icms TEXT, ipi TEXT, portaria_piscofins TEXT, uso_restrito TEXT,
  pmc INTEGER, pf INTEGER, preco_fracao INTEGER, preco_fracao_pmc INTEGER, preco_fracao_pf INTEGER,
  PRIMARY KEY (edicao, chave)
);
CREATE INDEX IF NOT EXISTS ix_preco_ean ON preco(ean);
CREATE INDEX IF NOT EXISTS ix_preco_tuss ON preco(tuss);
CREATE INDEX IF NOT EXISTS ix_preco_btiss ON preco(codigo_brasindice_tiss);
CREATE INDEX IF NOT EXISTS ix_preco_chave ON preco(chave);
"""
COLS = ["categoria", "codigo_laboratorio", "laboratorio", "codigo_item", "item", "codigo_apresentacao",
        "apresentacao", "ean", "tuss", "codigo_brasindice_tiss", "tipo", "fracao", "aliquota_icms", "ipi",
        "portaria_piscofins", "uso_restrito", "pmc", "pf", "preco_fracao", "preco_fracao_pmc", "preco_fracao_pf"]


def conectar(cfg: dict) -> sqlite3.Connection:
    Path(cfg["banco"]).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(cfg["banco"])
    con.row_factory = sqlite3.Row
    antigo = con.execute("SELECT sql FROM sqlite_master WHERE name='edicao'").fetchone()
    if antigo and "sha256" in antigo["sql"]:
        raise SystemExit(f"O banco {cfg['banco']} é da versão anterior. Renomeie-o e reimporte as edições.")
    con.executescript(ESQUEMA)
    return con


def _mesclar(itens: list[dict]) -> dict[str, dict]:
    """Junta linhas do mesmo item (ex.: PMC e PFB vêm em arquivos separados)."""
    por_chave: dict[str, dict] = {}
    for r in itens:
        atual = por_chave.setdefault(r["chave"], {})
        for k, v in r.items():
            if v not in (None, "") and atual.get(k) in (None, ""):
                atual[k] = v
    return por_chave


def importar(con, caminho: Path, numero: int | None, data_pub: str, cfg: dict) -> dict:
    h = sha256(caminho.read_bytes())
    ja = con.execute("SELECT edicao FROM arquivo WHERE sha256=?", (h,)).fetchone()
    if ja:
        return {"status": "ja_importada", "edicao": ja["edicao"]}
    dt.date.fromisoformat(data_pub)  # valida a data
    itens, info = ler_edicao(caminho, cfg)
    if not itens:
        raise ValueError("Arquivo sem itens: nada importado.")
    no_conteudo = {e for e in info["edicoes_no_conteudo"] if e}
    if numero is None:
        if len(no_conteudo) != 1:
            raise ValueError(f"Número da edição ausente no nome e ambíguo no conteúdo: {sorted(no_conteudo)}")
        numero = int(no_conteudo.pop())
    elif no_conteudo and {str(numero)} != {e.lstrip("0") or "0" for e in no_conteudo}:
        raise ValueError(f"Edição {numero} no nome, mas o conteúdo diz {sorted(no_conteudo)}. Confira o arquivo.")
    novos = _mesclar(itens)
    agora = dt.datetime.now().isoformat(timespec="seconds")
    with con:
        ed = con.execute("SELECT data_publicacao FROM edicao WHERE numero=?", (numero,)).fetchone()
        if ed and ed["data_publicacao"] != data_pub:
            raise ValueError(f"Edição {numero} já existe com data {ed['data_publicacao']}, não {data_pub}.")
        if not ed:
            con.execute("INSERT INTO edicao VALUES (?,?,0,?)", (numero, data_pub, agora))
        for chave, r in novos.items():
            existente = con.execute("SELECT * FROM preco WHERE edicao=? AND chave=?", (numero, chave)).fetchone()
            if existente:
                for c in COLS:  # completa o que faltava (ex.: PF chegando depois do PMC)
                    if r.get(c) not in (None, "") and existente[c] in (None, ""):
                        con.execute(f"UPDATE preco SET {c}=? WHERE edicao=? AND chave=?", (r[c], numero, chave))
            else:
                con.execute(f"INSERT INTO preco (edicao, chave, {', '.join(COLS)}) "
                            f"VALUES ({', '.join('?' * (len(COLS) + 2))})",
                            (numero, chave, *[r.get(c) for c in COLS]))
        con.execute("INSERT INTO arquivo VALUES (?,?,?,?,?)", (h, numero, caminho.name, len(itens), agora))
        con.execute("UPDATE edicao SET itens=(SELECT count(*) FROM preco WHERE edicao=?) WHERE numero=?",
                    (numero, numero))
    return {"status": "importada", "edicao": numero, "itens_no_arquivo": len(novos),
            "linhas_duplicadas": len(itens) - len(novos), "colunas": info["mapa"]}


def diff(con, numero: int, limite_variacao_pct: float = 0.0) -> dict:
    ant = con.execute("SELECT max(numero) n FROM edicao WHERE numero < ?", (numero,)).fetchone()["n"]
    if ant is None:
        return {"edicao": numero, "anterior": None, "novos": [], "removidos": [], "alterados": []}
    q = lambda e: {r["chave"]: dict(r) for r in con.execute("SELECT * FROM preco WHERE edicao=?", (e,))}
    a, b = q(ant), q(numero)
    novos = [b[k] for k in b.keys() - a.keys()]
    # Só conta como removido se a categoria (medicamento/solução/material) já chegou na edição nova;
    # assim um arquivo atrasado (ex.: Material) não vira "removido" em massa.
    cats_novas = {r["categoria"] for r in b.values()}
    removidos = [a[k] for k in a.keys() - b.keys() if a[k]["categoria"] in cats_novas]
    alterados = []
    for k in a.keys() & b.keys():
        for campo in CAMPOS_PRECO:
            if campo.startswith("preco_fracao") and (b[k]["fracao"] or "1").lstrip("0") in ("", "1"):
                continue  # fração 1 = mesmo preço da embalagem; não repete a linha
            pa, pb = a[k][campo], b[k][campo]
            if pa and pb and pa != pb:
                var = (pb - pa) * 100 / pa
                if abs(var) >= limite_variacao_pct:
                    alterados.append({"chave": k, "item": b[k]["item"], "apresentacao": b[k]["apresentacao"],
                                      "ean": b[k]["ean"], "tuss": b[k]["tuss"], "campo": campo,
                                      "antes": pa, "depois": pb, "variacao_pct": round(var, 2)})
    alterados.sort(key=lambda x: -abs(x["variacao_pct"]))
    return {"edicao": numero, "anterior": ant, "novos": novos, "removidos": removidos, "alterados": alterados}


def gravar_relatorio(d: dict, pasta: str) -> Path:
    Path(pasta).mkdir(parents=True, exist_ok=True)
    p = Path(pasta) / f"brasindice_mudancas_ed{d['edicao']}.csv"
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["tipo", "chave", "item", "apresentacao", "ean", "tuss", "campo", "antes", "depois", "variacao_%"])
        for r in d["alterados"]:
            w.writerow(["PRECO_ALTERADO", r["chave"], r["item"], r["apresentacao"], r["ean"], r["tuss"],
                        r["campo"], brl(r["antes"]), brl(r["depois"]), str(r["variacao_pct"]).replace(".", ",")])
        for tipo, lista in (("NOVO", d["novos"]), ("REMOVIDO", d["removidos"])):
            for r in lista:
                campo = "pmc" if r.get("pmc") else "pf"
                valor = brl(r.get(campo))
                antes, depois = ("", valor) if tipo == "NOVO" else (valor, "")
                w.writerow([tipo, r["chave"], r["item"], r["apresentacao"], r["ean"], r["tuss"],
                            campo, antes, depois, ""])
    return p


def preco_vigente(con, codigo: str, data: str) -> dict | None:
    """Preço vigente NA DATA DO ATENDIMENTO: a última edição publicada até essa data.
    `codigo` pode ser EAN, TUSS, código Brasíndice TISS ou a chave lab|item|apresentação."""
    r = con.execute(
        """SELECT p.*, e.data_publicacao FROM preco p JOIN edicao e ON e.numero = p.edicao
           WHERE (p.ean = ? OR p.tuss = ? OR p.chave = ? OR p.codigo_brasindice_tiss = ?)
             AND e.data_publicacao <= ?
           ORDER BY e.data_publicacao DESC, e.numero DESC LIMIT 1""",
        (codigo, codigo, codigo, codigo, data)).fetchone()
    return dict(r) if r else None


def valor_esperado(preco_centavos: int, ajuste_pct: float, quantidade: float = 1) -> int:
    """Valor que o convênio deveria pagar: preço Brasíndice × (1 + ajuste%) × quantidade.
    O ajuste vem do cadastro do convênio (ex.: 'Brasíndice PMC -15%' -> -15)."""
    v = Decimal(preco_centavos) * (Decimal(1) + Decimal(str(ajuste_pct)) / 100) * Decimal(str(quantidade))
    return int(v.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


# ------------------------------------------------------------------ fontes


def numero_e_data_do_nome(nome: str, cfg: dict) -> tuple[int | None, str | None]:
    base = Path(nome).stem
    data = None
    for padrao, ordem in ((cfg["regex_data"], (1, 2, 3)), (cfg.get("regex_data_dma", ""), (3, 2, 1))):
        if data or not padrao:
            continue
        for m in re.finditer(padrao, base):
            try:
                data = dt.date(*(int(m.group(i)) for i in ordem)).isoformat()
            except ValueError:
                continue
            base = base.replace(m.group(0), " ")
            break
    m = re.search(cfg["regex_edicao"], base, re.IGNORECASE)
    return (int(m.group(1)) if m else None), data


def fonte_pasta(con, cfg: dict) -> list[dict]:
    entrada, proc = Path(cfg["pasta_entrada"]), Path(cfg["pasta_processados"])
    entrada.mkdir(parents=True, exist_ok=True)
    proc.mkdir(parents=True, exist_ok=True)
    resultados = []
    for arq in sorted(entrada.iterdir()):
        if arq.suffix.lower() not in (".csv", ".txt", ".xlsx", ".zip"):
            continue
        numero, data = numero_e_data_do_nome(arq.name, cfg)
        if data is None:
            resultados.append({"arquivo": arq.name, "status": "ignorado",
                               "motivo": "nome sem data da edição (ex.: ed1247_2026-12-01.csv ou PMC_01122026.txt)"})
            continue
        try:
            r = importar(con, arq, numero, data, cfg)
        except ValueError as e:
            resultados.append({"arquivo": arq.name, "status": "erro", "motivo": str(e)})
            continue
        r["arquivo"] = arq.name
        arq.replace(proc / arq.name)
        resultados.append(r)
    return resultados


def fonte_portal(con, cfg: dict) -> list[dict]:
    """Baixa a última edição do portal. Exige seletores gravados e credenciais em variáveis
    de ambiente (BRASINDICE_USUARIO / BRASINDICE_SENHA). Nada é gravado em disco além do arquivo."""
    p = cfg["portal"]
    faltando = [k for k in ("url_login", "seletor_usuario", "seletor_senha", "seletor_entrar",
                            "url_downloads", "seletor_link_edicao", "seletor_numero_ultima_edicao") if not p.get(k)]
    if faltando:
        raise SystemExit("Modo portal sem configuração: preencha " + ", ".join(faltando) +
                         " em brasindice_config.json (grave com 'playwright codegen').")
    usuario, senha = os.environ.get("BRASINDICE_USUARIO"), os.environ.get("BRASINDICE_SENHA")
    if not usuario or not senha:
        raise SystemExit("Defina BRASINDICE_USUARIO e BRASINDICE_SENHA no ambiente (nunca no código).")
    from playwright.sync_api import sync_playwright  # import tardio: só exigido neste modo

    entrada = Path(cfg["pasta_entrada"])
    entrada.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        ctx = nav.new_context(accept_downloads=True)  # sessão só em memória
        pag = ctx.new_page()
        pag.goto(p["url_login"])
        pag.fill(p["seletor_usuario"], usuario)
        pag.fill(p["seletor_senha"], senha)
        pag.click(p["seletor_entrar"])
        pag.wait_for_load_state("networkidle")
        pag.goto(p["url_downloads"])
        txt = pag.inner_text(p["seletor_numero_ultima_edicao"])
        m = re.search(r"\d{3,5}", txt)
        if not m:
            raise RuntimeError(f"Número da edição não encontrado em: {txt!r}")
        numero = int(m.group(0))
        if con.execute("SELECT 1 FROM edicao WHERE numero=?", (numero,)).fetchone():
            nav.close()
            return [{"status": "sem_edicao_nova", "edicao": numero}]
        with pag.expect_download() as d:
            pag.click(p["seletor_link_edicao"].replace("{edicao}", str(numero)))
        destino = entrada / f"ed{numero}_{dt.date.today().isoformat()}{Path(d.value.suggested_filename).suffix}"
        d.value.save_as(destino)
        nav.close()
    # A data no nome é a do download; corrija com 'importar --data' se a publicação for outra.
    return fonte_pasta(con, cfg)


TABELAS_GDB = ("BRAPARAMETROS", "BRAESTADOS", "BRAPRECOS", "BRANOVOS", "BRAEXCLUIDOS")


def gdb_para_csv(gdb: Path, cfg: dict) -> list[Path]:
    """Exporta as tabelas do banco Firebird do Brasíndice (NNNc.GDB) para CSV. NÃO TESTADO.

    - BRAPRECOS: preços (BRAPREALIQ1..6 = preço por alíquota de ICMS; BRAESTADOS diz qual
      alíquota vale para cada UF). Vai para a pasta de entrada como edNNN_AAAA-MM-DD.csv,
      pronto para o `rodar`. Indique em "colunas" qual BRAPREALIQn é o PMC do PR.
    - BRANOVOS / BRAEXCLUIDOS: itens novos e excluídos na edição, segundo o próprio Brasíndice.
    - BRAPARAMETROS: número e data da edição.
    Requer: pip install firebird-driver, e a biblioteca cliente do Firebird instalada
    (o robô original usava fbembed.dll/gds32.dll que vêm com o programa Brasíndice).
    """
    from firebird.driver import connect  # import tardio: só exigido neste comando

    senha = os.environ.get("BRASINDICE_GDB_SENHA", "masterkey")  # padrão do Firebird, usado pelo robô
    saida_dir = Path(cfg["pasta_relatorios"]) / "gdb"
    saida_dir.mkdir(parents=True, exist_ok=True)
    gerados = []
    with connect(str(gdb), user="SYSDBA", password=senha, charset="WIN1252") as con:
        cur = con.cursor()
        cur.execute("SELECT FIRST 1 BRANUMEROEDICAO, BRADATAEDICAO FROM BRAPARAMETROS")
        numero, data = cur.fetchone()
        numero = int(re.sub(r"\D", "", str(numero)))
        d = data if isinstance(data, dt.date) else (data_tiss_br(str(data)) or dt.date.today())
        for tabela in TABELAS_GDB:
            cur.execute(f"SELECT * FROM {tabela}")
            cols = [c[0].strip() for c in cur.description]
            destino = (Path(cfg["pasta_entrada"]) / f"ed{numero}_{d.isoformat()}.csv" if tabela == "BRAPRECOS"
                       else saida_dir / f"ed{numero}_{tabela.lower()}.csv")
            destino.parent.mkdir(parents=True, exist_ok=True)
            with destino.open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(cols)
                for linha in cur:
                    w.writerow(["" if v is None else str(v).strip() for v in linha])
            gerados.append(destino)
    return gerados


def data_tiss_br(s: str) -> dt.date | None:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            return dt.datetime.strptime(s.strip()[:10], fmt).date()
        except ValueError:
            pass
    return None


def status(con, cfg: dict) -> dict:
    r = con.execute("SELECT * FROM edicao ORDER BY data_publicacao DESC, numero DESC LIMIT 1").fetchone()
    if not r:
        return {"ultima_edicao": None, "atraso": True, "dias_sem_edicao": None}
    dias = (dt.date.today() - dt.date.fromisoformat(r["data_publicacao"])).days
    return {"ultima_edicao": r["numero"], "data_publicacao": r["data_publicacao"], "itens": r["itens"],
            "dias_sem_edicao": max(dias, 0), "atraso": dias > cfg["alerta_dias_sem_edicao"]}


def rodar(cfg: dict) -> int:
    con = conectar(cfg)
    fonte = fonte_portal if cfg["fonte"] == "portal" else fonte_pasta
    res = fonte(con, cfg)
    erro = False
    for r in res:
        print(json.dumps(r, ensure_ascii=False, default=str))
        erro = erro or r.get("status") == "erro"
    for ed in sorted({r["edicao"] for r in res if r.get("status") == "importada"}):
        d = diff(con, ed)
        p = gravar_relatorio(d, cfg["pasta_relatorios"])
        print(f"Edição {ed}: {len(d['alterados'])} preços alterados, {len(d['novos'])} novos, "
              f"{len(d['removidos'])} removidos -> {p}")
    st = status(con, cfg)
    print(json.dumps({"status": st}, ensure_ascii=False))
    return 1 if erro else (2 if st["atraso"] else 0)


# ------------------------------------------------------------------ linha de comando


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Brasíndice diário — Tissify")
    ap.add_argument("--config")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("inspecionar"); s.add_argument("arquivo")
    s = sub.add_parser("importar"); s.add_argument("arquivo")
    s.add_argument("--edicao", type=int, help="se omitido, lê do conteúdo (layout de exportação)")
    s.add_argument("--data", required=True, help="data de publicação AAAA-MM-DD")
    sub.add_parser("rodar")
    s = sub.add_parser("diff"); s.add_argument("edicao", type=int); s.add_argument("--min-variacao", type=float, default=0)
    s = sub.add_parser("consultar"); s.add_argument("codigo"); s.add_argument("--data", default=dt.date.today().isoformat())
    s = sub.add_parser("esperado"); s.add_argument("codigo"); s.add_argument("--data", default=dt.date.today().isoformat())
    s.add_argument("--tipo", choices=["PMC", "PF", "FRACAO_PMC", "FRACAO_PF"], default="PMC",
                   help="FRACAO_* = preço da unidade (ampola, comprimido), quando o convênio paga por fração"); s.add_argument("--ajuste", type=float, default=0)
    s.add_argument("--quantidade", type=float, default=1)
    sub.add_parser("status")
    s = sub.add_parser("gdb-para-csv"); s.add_argument("gdb")
    a = ap.parse_args(argv)
    cfg = carregar_config(a.config)
    try:
        if a.cmd == "inspecionar":
            itens, info = ler_edicao(Path(a.arquivo), cfg)
            print(json.dumps({"colunas_reconhecidas": info["mapa"], "itens": len(itens), "exemplo": itens[:3]},
                             ensure_ascii=False, indent=2, default=str))
            return 0
        if a.cmd == "rodar":
            return rodar(cfg)
        if a.cmd == "gdb-para-csv":
            for g in gdb_para_csv(Path(a.gdb), cfg):
                print("Gerado:", g)
            return 0
        con = conectar(cfg)
        if a.cmd == "importar":
            print(json.dumps(importar(con, Path(a.arquivo), a.edicao, a.data, cfg), ensure_ascii=False, indent=2))
        elif a.cmd == "diff":
            d = diff(con, a.edicao, a.min_variacao)
            print(f"Edição {a.edicao} x {d['anterior']}: {len(d['alterados'])} alterados, "
                  f"{len(d['novos'])} novos, {len(d['removidos'])} removidos")
            print("Relatório:", gravar_relatorio(d, cfg["pasta_relatorios"]))
        elif a.cmd == "consultar":
            r = preco_vigente(con, a.codigo, a.data)
            print(json.dumps(r, ensure_ascii=False, indent=2) if r else "Não encontrado até essa data.")
        elif a.cmd == "esperado":
            r = preco_vigente(con, a.codigo, a.data)
            campo = {"PMC": "pmc", "PF": "pf", "FRACAO_PMC": "preco_fracao_pmc", "FRACAO_PF": "preco_fracao_pf"}[a.tipo]
            if r and not r.get(campo) and a.tipo == "FRACAO_PMC":
                campo = "preco_fracao"  # arquivos com cabeçalho trazem uma coluna só de fração
            if not r or not r.get(campo):
                print(f"Sem preço {a.tipo} para {a.codigo} até {a.data}."); return 1
            v = valor_esperado(r[campo], a.ajuste, a.quantidade)
            print(f"{r['item']} {r['apresentacao']} | edição {r['edicao']} ({r['data_publicacao']}) | "
                  f"{a.tipo} {brl(r[campo])} | ajuste {a.ajuste:+}% × {a.quantidade} = {brl(v)}")
        elif a.cmd == "status":
            st = status(con, cfg)
            print(json.dumps(st, ensure_ascii=False, indent=2))
            return 2 if st["atraso"] else 0
        return 0
    except (ValueError, RuntimeError, sqlite3.Error) as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

# =====================================================================================
# MODELO de brasindice_config.json (copie para um arquivo separado e ajuste)
# =====================================================================================
# {
#   "fonte": "pasta",
#   "pasta_entrada": "brasindice/entrada",
#   "alerta_dias_sem_edicao": 20,
#   "colunas": { "pmc": "PMC 19,5%", "pf": "PF 19,5%", "ean": "EAN" },
#   "largura_fixa": [],
#   "decimais_implicitos": 0,
#   "portal": {
#     "url_login": "", "seletor_usuario": "", "seletor_senha": "", "seletor_entrar": "",
#     "url_downloads": "", "seletor_link_edicao": "", "seletor_numero_ultima_edicao": ""
#   }
# }
# "colunas": quando o arquivo traz preço por alíquota de ICMS, aponte a coluna da
# alíquota usada no Paraná para medicamentos (confirme a alíquota vigente com o contador).
