#!/usr/bin/env python3
"""
ans_monitor.py — vigia diária de novidades da ANS para a Tissify.

O que faz (só biblioteca padrão do Python 3.10+, sem dependências):
  1. Lê cada fonte configurada: feed RSS/Atom, página HTML, listagem de diretório
     (dados abertos) ou arquivo (CSV/ZIP/PDF/XSD).
  2. Compara com a última leitura (SQLite) e registra o que é NOVO:
       - itens novos de feed;
       - links novos numa página ou listagem (= documento novo publicado);
       - arquivo cujo conteúdo mudou (SHA-256 diferente).
  3. Classifica cada novidade pela relevância para a Tissify (palavras-chave com
     peso: TISS, TUSS, glosa, recurso, prazo, imagem, laboratório...).
  4. Opcional: baixa os anexos relevantes (PDF, ZIP, XSD, XLSX, CSV) com hash.
  5. Gera o relatório do dia (Markdown + CSV) e, se houver webhook, avisa.
  6. Checa se as operadoras dos seus clientes continuam ativas no cadastro
     da ANS (CADOP). Operadora que some da lista = risco de não receber.

O que NÃO faz, de propósito:
  - Não aplica regra nova sozinho. Norma da ANS precisa de leitura humana
    (vigência, prazo de adoção, a quem se aplica). O monitor detecta, filtra e
    entrega o documento; a decisão de mudar tabela/XSD/checklist é sua.
  - Não desliga a verificação de certificado TLS. Se o gov.br falhar por cadeia
    ICP-Brasil, aponte SSL_CERT_FILE para um bundle com a cadeia, não use verify=False.

Uso:
  python ans_monitor.py init                 # cria ans_monitor_config.json de exemplo
  python ans_monitor.py testar-fontes        # mostra quais fontes abrem e o que foi achado
  python ans_monitor.py rodar                # rotina diária (primeira execução = linha de base)
  python ans_monitor.py novidades --dias 30  # lista o que foi detectado
  python ans_monitor.py marcar ID --status lido|aplicado|ignorar [--nota "..."]

Códigos de saída de `rodar`: 0 ok; 1 alguma fonte falhou; 3 há novidade de prioridade ALTA
(ou operadora de cliente sumiu do cadastro).

Agendamento: cron `15 7 * * * cd /caminho && python3 ans_monitor.py rodar`
ou Agendador de Tarefas do Windows. Ver a seção 16 da base de conhecimento.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import html
import io
import json
import os
import re
import sqlite3
import sys
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from pathlib import Path

VERSAO = "1.0"
USER_AGENT = "tissify-ans-monitor/1.0 (+uso interno)"

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
# ATENÇÃO: as URLs abaixo NÃO foram conferidas (os sites do governo não abriam no
# ambiente onde este arquivo foi escrito). Rode `testar-fontes` e corrija o que falhar.
FONTES_PADRAO = [
    {"id": "ans_noticias", "nome": "ANS — notícias", "tipo": "pagina",
     "url": "https://www.gov.br/ans/pt-br/assuntos/noticias",
     "filtro_links": "/assuntos/noticias/"},
    {"id": "padrao_tiss", "nome": "Padrão TISS — página oficial (versões e componentes)", "tipo": "pagina",
     "url": "https://www.gov.br/ans/pt-br/assuntos/prestadores/padrao-para-troca-de-informacao-de-saude-suplementar-2013-tiss",
     "peso_extra": 5, "baixar_anexos": True},
    {"id": "consultas_publicas", "nome": "ANS — consultas públicas", "tipo": "pagina",
     "url": "https://www.gov.br/ans/pt-br/acesso-a-informacao/participacao-da-sociedade/consultas-publicas"},
    {"id": "pda_raiz", "nome": "Dados abertos ANS — pastas (PDA)", "tipo": "listagem",
     "url": "https://dadosabertos.ans.gov.br/FTP/PDA/"},
    {"id": "cadop_ativas", "nome": "Operadoras ativas (CADOP)", "tipo": "arquivo",
     "url": "https://dadosabertos.ans.gov.br/FTP/PDA/operadoras_de_plano_de_saude_ativas/Relatorio_cadop.csv",
     "papel": "cadop"},
]

# Palavras-chave e pesos. Texto comparado sem acento e em minúsculas.
PALAVRAS_PADRAO = {
    # núcleo do serviço
    "tiss": 5, "tuss": 5, "glosa": 6, "recurso de glosa": 8, "demonstrativo": 4,
    "tabela 38": 8, "terminologia": 3, "componente": 2, "xsd": 5, "schema": 3,
    "versao": 1, "prazo": 2, "vigencia": 2, "entra em vigor": 3, "obrigatori": 2,
    "prestador": 3, "contratualizacao": 5, "reajuste": 3, "pagamento": 3,
    "rn 503": 6, "rn 504": 4, "resolucao normativa": 3, "consulta publica": 3,
    "rol de procedimentos": 4, "diretriz de utilizacao": 5, "dut": 3, "cobertura": 2,
    # perfil dos clientes (imagem e laboratório)
    "imagem": 2, "radiologia": 3, "ressonancia": 3, "tomografia": 3, "ultrassonografia": 3,
    "pet-ct": 3, "mamografia": 3, "laboratorio": 2, "analises clinicas": 3, "exame": 1,
    "sadt": 4, "sp/sadt": 4, "contraste": 3,
    # risco de operadora
    "liquidacao": 6, "direcao fiscal": 6, "alienacao de carteira": 5, "cancelamento de registro": 6,
    "suspensao de comercializacao": 3, "portabilidade": 1,
}

LIMITE_ALTA = 8   # pontuação a partir da qual a novidade é ALTA
LIMITE_MEDIA = 4

CONFIG_PADRAO = {
    "banco": "ans_monitor/ans_monitor.sqlite",
    "pasta_relatorios": "ans_monitor/relatorios",
    "pasta_anexos": "ans_monitor/anexos",
    "baixar_anexos": False,          # True = baixa anexos relevantes de todas as fontes
    "limite_anexo_mb": 80,
    "timeout_s": 60,
    "fontes": FONTES_PADRAO,
    "palavras": PALAVRAS_PADRAO,
    # registros ANS (6 dígitos) das operadoras com que seus clientes faturam:
    "operadoras_clientes": {},       # ex.: {"000000": "Operadora Exemplo"}
    "webhook_env": "ANS_MONITOR_WEBHOOK",  # nome da variável de ambiente com a URL (opcional)
}


def carregar_config(caminho: str | None) -> dict:
    cfg = json.loads(json.dumps(CONFIG_PADRAO))
    p = Path(caminho or "ans_monitor_config.json")
    if p.exists():
        cfg.update(json.loads(p.read_text(encoding="utf-8")))
    return cfg


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def sem_acento(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def agora() -> str:
    return dt.datetime.now().replace(microsecond=0).isoformat()


def baixar(url: str, timeout: int, limite_bytes: int | None = None) -> tuple[bytes, dict]:
    """GET com verificação TLS normal. Aceita file:// (útil para testes)."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        cab = {k.lower(): v for k, v in r.headers.items()} if r.headers else {}
        partes, total = [], 0
        while True:
            bloco = r.read(1 << 20)
            if not bloco:
                break
            total += len(bloco)
            if limite_bytes and total > limite_bytes:
                raise ValueError(f"arquivo maior que o limite ({limite_bytes // 2**20} MB)")
            partes.append(bloco)
    return b"".join(partes), cab


def decodificar(dados: bytes, cab: dict) -> str:
    m = re.search(r"charset=([\w-]+)", cab.get("content-type", ""), re.I)
    for enc in ([m.group(1)] if m else []) + ["utf-8", "cp1252"]:
        try:
            return dados.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return dados.decode("utf-8", "replace")


class _Links(HTMLParser):
    """Extrai links (href + texto) e o texto visível, ignorando script/style/nav/footer."""
    IGNORAR = {"script", "style", "noscript", "nav", "footer", "header"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.texto: list[str] = []
        self._href = None
        self._buf: list[str] = []
        self._ignorar = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.IGNORAR:
            self._ignorar += 1
        if tag == "a" and not self._ignorar:  # links de menu/rodapé não são conteúdo
            self._href = dict(attrs).get("href")
            self._buf = []

    def handle_endtag(self, tag):
        if tag in self.IGNORAR and self._ignorar:
            self._ignorar -= 1
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._buf).split())))
            self._href = None

    def handle_data(self, data):
        if self._href is not None:
            self._buf.append(data)
        if not self._ignorar:
            self.texto.append(data)


def extrair_links(html_txt: str, base: str) -> tuple[list[dict], str]:
    p = _Links()
    p.feed(html_txt)
    vistos, links = set(), []
    for href, txt in p.links:
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        url = urllib.parse.urljoin(base, href).split("#")[0]
        if url in vistos:
            continue
        vistos.add(url)
        links.append({"url": url, "titulo": txt or Path(urllib.parse.urlparse(url).path).name})
    texto = " ".join(" ".join(p.texto).split())
    return links, texto


def ler_feed(xml_txt: str) -> list[dict]:
    raiz = ET.fromstring(xml_txt.encode("utf-8") if isinstance(xml_txt, str) else xml_txt)
    itens = []
    tira = lambda t: t.split("}")[-1]
    for el in raiz.iter():
        if tira(el.tag) not in ("item", "entry"):
            continue
        d = {tira(c.tag): (c.text or "").strip() for c in el}
        link = d.get("link", "")
        if not link:
            for c in el:
                if tira(c.tag) == "link" and c.get("href"):
                    link = c.get("href")
                    break
        itens.append({
            "chave": d.get("guid") or d.get("id") or link or d.get("title", ""),
            "titulo": html.unescape(d.get("title", "")),
            "url": link,
            "data": d.get("pubDate") or d.get("updated") or d.get("published") or d.get("date", ""),
            "resumo": re.sub(r"<[^>]+>", " ", html.unescape(d.get("description") or d.get("summary", "")))[:500],
        })
    return itens


def pontuar(texto: str, palavras: dict, extra: int = 0) -> tuple[int, list[str]]:
    t = sem_acento(texto)
    achadas = [p for p in palavras if re.search(r"(?<![a-z0-9])" + re.escape(sem_acento(p)), t)]
    total = sum(palavras[p] for p in achadas)
    return (total + extra if achadas else 0), achadas


def prioridade(pontos: int) -> str:
    return "ALTA" if pontos >= LIMITE_ALTA else "MEDIA" if pontos >= LIMITE_MEDIA else "BAIXA"


# ---------------------------------------------------------------------------
# Banco
# ---------------------------------------------------------------------------
ESQUEMA = """
CREATE TABLE IF NOT EXISTS fonte_estado(
  fonte TEXT PRIMARY KEY, ultima_leitura TEXT, ultimo_ok TEXT, sha256 TEXT, erro TEXT, leituras INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS visto(
  fonte TEXT, chave TEXT, primeira_vez TEXT, PRIMARY KEY(fonte, chave));
CREATE TABLE IF NOT EXISTS novidade(
  id INTEGER PRIMARY KEY AUTOINCREMENT, detectada_em TEXT, fonte TEXT, tipo TEXT,
  titulo TEXT, url TEXT, data_publicacao TEXT, pontos INTEGER, prioridade TEXT,
  palavras TEXT, anexo TEXT, anexo_sha256 TEXT, status TEXT DEFAULT 'novo', nota TEXT);
CREATE TABLE IF NOT EXISTS cadop(
  registro TEXT PRIMARY KEY, razao_social TEXT, cnpj TEXT, modalidade TEXT, uf TEXT,
  visto_em TEXT, ativo INTEGER);
"""


def conectar(cfg: dict) -> sqlite3.Connection:
    p = Path(cfg["banco"])
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def ja_visto(con, fonte: str, chave: str) -> bool:
    return con.execute("SELECT 1 FROM visto WHERE fonte=? AND chave=?", (fonte, chave)).fetchone() is not None


def marcar_visto(con, fonte: str, chave: str):
    con.execute("INSERT OR IGNORE INTO visto VALUES(?,?,?)", (fonte, chave, agora()))


# ---------------------------------------------------------------------------
# Leitura das fontes
# ---------------------------------------------------------------------------
EXT_ANEXO = (".pdf", ".zip", ".xsd", ".xlsx", ".xls", ".csv", ".ods", ".docx")


def ler_fonte(fonte: dict, cfg: dict) -> dict:
    """Devolve {'itens': [...], 'sha256': str, 'bruto': bytes}. Cada item: chave, titulo, url, data, resumo."""
    lim = int(cfg["limite_anexo_mb"]) * 2**20
    dados, cab = baixar(fonte["url"], cfg["timeout_s"], lim)
    h = hashlib.sha256(dados).hexdigest()
    tipo = fonte["tipo"]
    if tipo == "arquivo":
        return {"itens": [], "sha256": h, "bruto": dados}
    txt = decodificar(dados, cab)
    if tipo == "rss":
        return {"itens": ler_feed(txt), "sha256": h, "bruto": dados}
    links, texto = extrair_links(txt, fonte["url"])
    filtro = fonte.get("filtro_links")
    dominio = urllib.parse.urlparse(fonte["url"]).netloc
    itens = []
    for l in links:
        u = urllib.parse.urlparse(l["url"])
        if u.scheme in ("http", "https") and u.netloc and u.netloc != dominio and not l["url"].lower().endswith(EXT_ANEXO):
            continue  # link externo que não é documento (redes sociais, outros órgãos)
        if filtro and filtro not in l["url"] and not l["url"].lower().endswith(EXT_ANEXO):
            continue
        if tipo == "listagem" and (l["titulo"] in ("Parent Directory", "../") or "?C=" in l["url"]):
            continue
        itens.append({"chave": l["url"], "titulo": l["titulo"], "url": l["url"], "data": "", "resumo": ""})
    # hash do texto visível normalizado (menos ruído que o HTML bruto)
    return {"itens": itens, "sha256": hashlib.sha256(texto.encode()).hexdigest(), "bruto": dados}


def salvar_anexo(url: str, cfg: dict) -> tuple[str, str]:
    dados, _ = baixar(url, cfg["timeout_s"], int(cfg["limite_anexo_mb"]) * 2**20)
    h = hashlib.sha256(dados).hexdigest()
    nome = re.sub(r"[^\w.\-]", "_", Path(urllib.parse.urlparse(url).path).name or "anexo")[:120]
    pasta = Path(cfg["pasta_anexos"]) / dt.date.today().isoformat()
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"{h[:10]}_{nome}"
    destino.write_bytes(dados)
    return str(destino), h


# ---------------------------------------------------------------------------
# CADOP: operadoras dos clientes continuam ativas?
# ---------------------------------------------------------------------------
def ler_cadop(dados: bytes) -> dict[str, dict]:
    txt = None
    for enc in ("utf-8-sig", "cp1252"):
        try:
            txt = dados.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    amostra = txt[:5000]
    sep = ";" if amostra.count(";") >= amostra.count(",") else ","
    leitor = csv.DictReader(io.StringIO(txt), delimiter=sep)
    norm = {c: sem_acento(c).replace(" ", "_") for c in (leitor.fieldnames or [])}

    def col(*nomes):
        for c, n in norm.items():
            if any(x in n for x in nomes):
                return c
        return None

    c_reg = col("registro_ans", "registro_operadora", "reg_ans", "registro")
    c_raz, c_cnpj = col("razao_social"), col("cnpj")
    c_mod, c_uf = col("modalidade"), col("uf")
    if not c_reg:
        raise ValueError(f"CADOP sem coluna de registro ANS. Colunas: {leitor.fieldnames}")
    out = {}
    for r in leitor:
        reg = re.sub(r"\D", "", r.get(c_reg) or "").zfill(6)  # chave canônica: 6 dígitos
        if reg.strip("0"):
            out[reg] = {"razao_social": (r.get(c_raz) or "").strip(), "cnpj": re.sub(r"\D", "", r.get(c_cnpj) or ""),
                        "modalidade": (r.get(c_mod) or "").strip(), "uf": (r.get(c_uf) or "").strip()}
    return out


def conferir_cadop(con, dados: bytes, cfg: dict, fonte_id: str) -> list[dict]:
    atuais = ler_cadop(dados)
    if len(atuais) < 100:
        raise ValueError(f"CADOP com só {len(atuais)} operadoras; arquivo incompleto, nada foi alterado")
    eventos = []
    havia_base = con.execute("SELECT count(*) FROM cadop").fetchone()[0] > 0
    antes = {r["registro"]: dict(r) for r in con.execute("SELECT * FROM cadop WHERE ativo=1")}
    for reg in antes.keys() - atuais.keys():
        con.execute("UPDATE cadop SET ativo=0, visto_em=? WHERE registro=?", (agora(), reg))
        cliente = reg in cfg["operadoras_clientes"]
        eventos.append({"tipo": "OPERADORA_SAIU_DO_CADASTRO", "titulo":
                        f"{antes[reg]['razao_social']} (reg. {reg}) saiu da lista de operadoras ativas"
                        + (" — OPERADORA DE CLIENTE" if cliente else ""),
                        "url": "", "pontos": 99 if cliente else 3})
    for reg, d in atuais.items():
        novo = reg not in antes
        con.execute("""INSERT INTO cadop VALUES(?,?,?,?,?,?,1) ON CONFLICT(registro) DO UPDATE SET
                       razao_social=excluded.razao_social, cnpj=excluded.cnpj, modalidade=excluded.modalidade,
                       uf=excluded.uf, visto_em=excluded.visto_em, ativo=1""",
                    (reg, d["razao_social"], d["cnpj"], d["modalidade"], d["uf"], agora()))
        if novo and havia_base and d["uf"].upper() == "PR":
            eventos.append({"tipo": "OPERADORA_NOVA_PR", "titulo": f"Nova operadora ativa no PR: {d['razao_social']} (reg. {reg})",
                            "url": "", "pontos": 4})
    for reg, nome in cfg["operadoras_clientes"].items():
        reg6 = re.sub(r"\D", "", reg).zfill(6)
        if reg6 not in atuais and not any(reg6 in e["titulo"] for e in eventos):
            eventos.append({"tipo": "OPERADORA_CLIENTE_AUSENTE", "titulo":
                            f"{nome} (reg. {reg6}) não está na lista de operadoras ativas — conferir registro e situação",
                            "url": "", "pontos": 99})
    return eventos


# ---------------------------------------------------------------------------
# Rotina
# ---------------------------------------------------------------------------
def registrar(con, fonte_id: str, ev: dict, palavras: list[str], anexo=("", "")) -> int:
    cur = con.execute("""INSERT INTO novidade(detectada_em, fonte, tipo, titulo, url, data_publicacao, pontos, prioridade,
                         palavras, anexo, anexo_sha256) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                      (agora(), fonte_id, ev["tipo"], ev["titulo"], ev.get("url", ""), ev.get("data", ""),
                       ev["pontos"], prioridade(ev["pontos"]), ", ".join(palavras), anexo[0], anexo[1]))
    return cur.lastrowid


def processar_fonte(con, fonte: dict, cfg: dict) -> dict:
    fid = fonte["id"]
    estado = con.execute("SELECT * FROM fonte_estado WHERE fonte=?", (fid,)).fetchone()
    primeira = estado is None or not estado["ultimo_ok"]
    res = ler_fonte(fonte, cfg)
    novos = 0
    extra = int(fonte.get("peso_extra", 0))
    baixa_anexo = fonte.get("baixar_anexos", cfg["baixar_anexos"])

    if fonte.get("papel") == "cadop":
        if not estado or estado["sha256"] != res["sha256"]:
            for ev in conferir_cadop(con, res["bruto"], cfg, fid):
                registrar(con, fid, ev, [])
                novos += 1
    elif fonte["tipo"] == "arquivo":
        if estado and estado["sha256"] and estado["sha256"] != res["sha256"]:
            ev = {"tipo": "ARQUIVO_ALTERADO", "titulo": f"{fonte['nome']}: conteúdo mudou", "url": fonte["url"],
                  "pontos": max(LIMITE_MEDIA, extra)}
            anexo = salvar_anexo(fonte["url"], cfg) if baixa_anexo else ("", "")
            registrar(con, fid, ev, [], anexo)
            novos += 1
    else:
        for it in res["itens"]:
            if ja_visto(con, fid, it["chave"]):
                continue
            marcar_visto(con, fid, it["chave"])
            if primeira:
                continue  # primeira leitura = linha de base; nada vira novidade
            pts, achadas = pontuar(f"{it['titulo']} {it['resumo']} {it['url']}", cfg["palavras"], extra)
            tipo = "DOCUMENTO_NOVO" if it["url"].lower().endswith(EXT_ANEXO) else (
                "ITEM_FEED" if fonte["tipo"] == "rss" else "LINK_NOVO")
            if fonte["tipo"] == "listagem":
                pts = max(pts, LIMITE_MEDIA)  # pasta/arquivo novo em dados abertos sempre merece olhar
            anexo = ("", "")
            if baixa_anexo and tipo == "DOCUMENTO_NOVO" and pts >= LIMITE_MEDIA:
                try:
                    anexo = salvar_anexo(it["url"], cfg)
                except Exception as e:  # anexo é bônus; não derruba a fonte
                    anexo = (f"falha ao baixar: {e}", "")
            registrar(con, fid, {"tipo": tipo, "titulo": it["titulo"], "url": it["url"], "data": it["data"],
                                 "pontos": pts}, achadas, anexo)
            novos += 1
        if estado and estado["sha256"] and estado["sha256"] != res["sha256"] and novos == 0 and fonte.get("avisar_texto_mudou", True):
            pts = max(extra, 1)
            registrar(con, fid, {"tipo": "PAGINA_ALTERADA", "titulo": f"{fonte['nome']}: o texto da página mudou, sem link novo",
                                 "url": fonte["url"], "pontos": pts}, [])
            novos += 1

    con.execute("""INSERT INTO fonte_estado(fonte, ultima_leitura, ultimo_ok, sha256, erro, leituras) VALUES(?,?,?,?,NULL,1)
                   ON CONFLICT(fonte) DO UPDATE SET ultima_leitura=excluded.ultima_leitura, ultimo_ok=excluded.ultimo_ok,
                   sha256=excluded.sha256, erro=NULL, leituras=leituras+1""", (fid, agora(), agora(), res["sha256"]))
    return {"fonte": fid, "ok": True, "itens_lidos": len(res["itens"]), "novidades": novos, "linha_de_base": primeira}


def relatorio(con, cfg: dict, desde: str) -> tuple[Path, Path, list[sqlite3.Row]]:
    linhas = con.execute("""SELECT * FROM novidade WHERE detectada_em >= ? AND status != 'ignorar'
                            ORDER BY pontos DESC, id""", (desde,)).fetchall()
    pasta = Path(cfg["pasta_relatorios"])
    pasta.mkdir(parents=True, exist_ok=True)
    dia = dt.date.today().isoformat()
    p_csv, p_md = pasta / f"ans_novidades_{dia}.csv", pasta / f"ans_novidades_{dia}.md"
    with p_csv.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "prioridade", "pontos", "fonte", "tipo", "titulo", "url", "data_publicacao", "palavras", "anexo", "status"])
        for r in linhas:
            w.writerow([r["id"], r["prioridade"], r["pontos"], r["fonte"], r["tipo"], r["titulo"], r["url"],
                        r["data_publicacao"], r["palavras"], r["anexo"], r["status"]])
    md = [f"# Novidades da ANS — {dia}", ""]
    for pr in ("ALTA", "MEDIA", "BAIXA"):
        grupo = [r for r in linhas if r["prioridade"] == pr]
        if not grupo:
            continue
        md += [f"## {pr} ({len(grupo)})", ""]
        for r in grupo:
            link = f" — {r['url']}" if r["url"] else ""
            pal = f" _(palavras: {r['palavras']})_" if r["palavras"] else ""
            md.append(f"- [{r['id']}] **{r['titulo']}**{link}{pal}")
        md.append("")
    if not linhas:
        md.append("Nada novo.")
    md += ["", "Depois de ler: `python ans_monitor.py marcar ID --status lido|aplicado|ignorar`."]
    p_md.write_text("\n".join(md), encoding="utf-8")
    return p_csv, p_md, linhas


def avisar(cfg: dict, texto: str):
    url = os.getenv(cfg.get("webhook_env") or "", "").strip()
    if not url:
        return
    try:
        req = urllib.request.Request(url, data=json.dumps({"text": texto}).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
        urllib.request.urlopen(req, timeout=15).close()
    except Exception as e:  # aviso nunca derruba a rotina
        print(f"Aviso: webhook falhou: {e}", file=sys.stderr)


def rodar(cfg: dict) -> int:
    con = conectar(cfg)
    inicio = agora()
    falhou = False
    for fonte in cfg["fontes"]:
        if fonte.get("ativa", True) is False:
            continue
        try:
            r = processar_fonte(con, fonte, cfg)
            con.commit()
            print(json.dumps(r, ensure_ascii=False))
        except Exception as e:
            con.rollback()
            falhou = True
            con.execute("""INSERT INTO fonte_estado(fonte, ultima_leitura, erro) VALUES(?,?,?)
                           ON CONFLICT(fonte) DO UPDATE SET ultima_leitura=excluded.ultima_leitura, erro=excluded.erro""",
                        (fonte["id"], agora(), f"{type(e).__name__}: {e}"))
            con.commit()
            print(json.dumps({"fonte": fonte["id"], "ok": False, "erro": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
    p_csv, p_md, linhas = relatorio(con, cfg, inicio)
    altas = [r for r in linhas if r["prioridade"] == "ALTA"]
    print(f"{len(linhas)} novidades ({len(altas)} ALTA) -> {p_md}")
    if linhas:
        resumo = "; ".join(r["titulo"][:90] for r in (altas or linhas)[:5])
        avisar(cfg, f"ANS: {len(linhas)} novidades, {len(altas)} de prioridade ALTA. {resumo}")
    return 3 if altas else 1 if falhou else 0


def testar_fontes(cfg: dict) -> int:
    ruins = 0
    for f in cfg["fontes"]:
        try:
            r = ler_fonte(f, cfg)
            amostra = [i["titulo"][:70] for i in r["itens"][:5]]
            print(f"OK    {f['id']:<20} {f['tipo']:<8} {len(r['itens'])} itens  {amostra}")
        except Exception as e:
            ruins += 1
            print(f"FALHA {f['id']:<20} {f['url']}\n      {type(e).__name__}: {e}")
    return 1 if ruins else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--config")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    sub.add_parser("testar-fontes")
    sub.add_parser("rodar")
    s = sub.add_parser("novidades"); s.add_argument("--dias", type=int, default=7)
    s.add_argument("--status", default=None)
    s = sub.add_parser("marcar"); s.add_argument("id", type=int)
    s.add_argument("--status", required=True, choices=["novo", "lido", "aplicado", "ignorar"]); s.add_argument("--nota", default="")
    a = ap.parse_args(argv)
    cfg = carregar_config(a.config)

    if a.cmd == "init":
        p = Path(a.config or "ans_monitor_config.json")
        if p.exists():
            print(f"{p} já existe; nada foi alterado.")
            return 0
        p.write_text(json.dumps(CONFIG_PADRAO, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Criado {p}. Preencha 'operadoras_clientes' e rode testar-fontes.")
        return 0
    if a.cmd == "testar-fontes":
        return testar_fontes(cfg)
    if a.cmd == "rodar":
        return rodar(cfg)
    con = conectar(cfg)
    if a.cmd == "novidades":
        desde = (dt.datetime.now() - dt.timedelta(days=a.dias)).isoformat()
        q, par = "SELECT * FROM novidade WHERE detectada_em >= ?", [desde]
        if a.status:
            q += " AND status = ?"; par.append(a.status)
        for r in con.execute(q + " ORDER BY pontos DESC, id", par):
            print(f"[{r['id']}] {r['prioridade']:<5} {r['status']:<8} {r['fonte']:<18} {r['titulo'][:90]}  {r['url']}")
        return 0
    if a.cmd == "marcar":
        n = con.execute("UPDATE novidade SET status=?, nota=? WHERE id=?", (a.status, a.nota, a.id)).rowcount
        con.commit()
        print("ok" if n else f"id {a.id} não encontrado")
        return 0 if n else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
