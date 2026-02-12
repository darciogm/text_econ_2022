"""
Funções de parsing HTML para extração de dados de tabelas ASP.NET GridView.
"""

import re
import logging
from typing import Optional

from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)


def parse_table_headers(table: Tag) -> list[str]:
    """Extrai os cabeçalhos de uma tabela HTML.

    Procura <th> no <thead> ou na primeira <tr>.
    """
    headers = []

    # Tentar <thead> primeiro
    thead = table.find("thead")
    if thead:
        ths = thead.find_all("th")
        if ths:
            headers = [th.get_text(strip=True) for th in ths]
            return headers

    # Fallback: primeira <tr> com <th>
    first_row = table.find("tr")
    if first_row:
        ths = first_row.find_all("th")
        if ths:
            headers = [th.get_text(strip=True) for th in ths]

    return headers


def parse_table_rows(table: Tag, headers: list[str]) -> list[dict[str, str]]:
    """Extrai as linhas de dados de uma tabela HTML.

    Ignora a linha de cabeçalho e linhas de paginação.
    """
    rows = []
    all_trs = table.find_all("tr")

    for tr in all_trs:
        # Pular linha de cabeçalho (contém <th>)
        if tr.find("th"):
            continue

        # Pular linha de paginação (contém <table> aninhada ou links numerados)
        if _is_pagination_row(tr):
            continue

        tds = tr.find_all("td")
        if not tds:
            continue

        row_data = {}
        for i, td in enumerate(tds):
            key = headers[i] if i < len(headers) else f"coluna_{i}"
            row_data[key] = td.get_text(strip=True)

        # Ignorar linhas completamente vazias
        if any(v for v in row_data.values()):
            rows.append(row_data)

    return rows


def _is_pagination_row(tr: Tag) -> bool:
    """Verifica se uma <tr> é uma linha de paginação do GridView.

    Linhas de paginação tipicamente contêm uma <table> interna com links
    numerados ou <span> com o número da página atual.
    """
    tds = tr.find_all("td")
    if len(tds) == 1:
        td = tds[0]
        # GridView coloca paginação em colspan com <table> interna
        if td.get("colspan"):
            return True
        inner_table = td.find("table")
        if inner_table:
            return True
    return False


def extract_table_from_html(html: str, table_id: Optional[str] = None) -> Optional[Tag]:
    """Encontra a tabela de resultados no HTML.

    Se table_id for fornecido, busca por id. Caso contrário, tenta
    encontrar a tabela principal de dados.
    """
    soup = BeautifulSoup(html, "lxml")

    if table_id:
        table = soup.find("table", {"id": table_id})
        if table:
            return table

    # Fallback: procurar tabelas com classe típica de GridView
    for table in soup.find_all("table"):
        # GridViews geralmente têm muitas <tr> com <td>
        data_rows = [
            tr for tr in table.find_all("tr")
            if tr.find_all("td") and not tr.find("th")
        ]
        if len(data_rows) >= 1:
            return table

    return None


def extract_pagination_info(html: str, table_id: Optional[str] = None) -> dict:
    """Extrai informações de paginação de uma tabela GridView.

    Retorna:
        dict com:
            - has_pagination: bool
            - current_page: int
            - total_pages: int
            - page_links: list[dict] com 'page_number' e 'is_current'
    """
    soup = BeautifulSoup(html, "lxml")
    info = {
        "has_pagination": False,
        "current_page": 1,
        "total_pages": 1,
        "page_links": [],
    }

    table = None
    if table_id:
        table = soup.find("table", {"id": table_id})
    if not table:
        tables = soup.find_all("table")
        for t in tables:
            if t.find("th"):
                table = t
                break

    if not table:
        return info

    # Procurar linha de paginação (tipicamente última <tr> com colspan ou tabela interna)
    all_trs = table.find_all("tr")
    pag_row = None
    for tr in reversed(all_trs):
        tds = tr.find_all("td")
        if len(tds) == 1:
            td = tds[0]
            if td.get("colspan") or td.find("table"):
                pag_row = tr
                break

    if not pag_row:
        return info

    info["has_pagination"] = True

    # Extrair links de página
    # Página atual: <span> com o número
    # Outras páginas: <a href="javascript:__doPostBack(...)">N</a>
    pag_td = pag_row.find("td")
    inner_table = pag_td.find("table")
    container = inner_table if inner_table else pag_td

    page_elements = container.find_all(["a", "span"])
    for elem in page_elements:
        text = elem.get_text(strip=True)
        if not text.isdigit():
            continue
        page_num = int(text)
        is_current = elem.name == "span"
        info["page_links"].append({
            "page_number": page_num,
            "is_current": is_current,
        })
        if is_current:
            info["current_page"] = page_num

    if info["page_links"]:
        info["total_pages"] = max(p["page_number"] for p in info["page_links"])

    return info


def extract_dropdown_options(html: str, select_id: Optional[str] = None) -> list[dict]:
    """Extrai as opções de um <select> (dropdown).

    Retorna lista de dicts com 'value' e 'text'.
    Ignora opções com value vazio ou texto tipo '-- Selecione --'.
    """
    soup = BeautifulSoup(html, "lxml")

    select = None
    if select_id:
        select = soup.find("select", {"id": select_id})
    if not select:
        select = soup.find("select")

    if not select:
        return []

    options = []
    for option in select.find_all("option"):
        value = option.get("value", "").strip()
        text = option.get_text(strip=True)

        # Pular opção padrão
        if not value or value == "0" or value == "-1":
            continue
        if re.search(r"selecione|escolha|--", text, re.IGNORECASE):
            continue

        options.append({"value": value, "text": text})

    return options


def check_no_results(html: str) -> bool:
    """Verifica se a página indica que não há resultados."""
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text(separator=" ", strip=True).lower()

    no_result_phrases = [
        "nenhum registro encontrado",
        "nenhum resultado",
        "não foram encontrados",
        "nao foram encontrados",
        "sem resultados",
        "nenhuma sanção encontrada",
        "nenhuma sancao encontrada",
    ]

    return any(phrase in text for phrase in no_result_phrases)
