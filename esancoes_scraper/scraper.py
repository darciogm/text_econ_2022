"""
Classe principal do scraper de e-Sanções BEC/SP.

Usa Playwright para navegação e interação com o sistema ASP.NET Web Forms,
e BeautifulSoup (via parser.py) para extração dos dados das tabelas.
"""

import asyncio
import logging
import os
import time
from datetime import datetime
from typing import Optional

import pandas as pd
from playwright.async_api import async_playwright, Page, Browser, BrowserContext

from config import (
    SANCOES_URL,
    ROBOTS_URL,
    USER_AGENT,
    VIEWPORT,
    DEFAULT_TIMEOUT_MS,
    DELAY_BETWEEN_PAGES,
    DELAY_BETWEEN_TYPES,
    DELAY_AFTER_SELECT,
    MAX_RETRIES,
    RETRY_BACKOFF_BASE,
    OUTPUT_DIR,
    DEBUG_DIR,
    OUTPUT_CSV,
    OUTPUT_JSON,
    OUTPUT_EXCEL,
    PARTIAL_CSV,
)
from parser import (
    extract_dropdown_options,
    extract_table_from_html,
    parse_table_headers,
    parse_table_rows,
    extract_pagination_info,
    check_no_results,
)

logger = logging.getLogger(__name__)


class ESancoesScraper:
    """Scraper para o sistema e-Sanções da BEC/SP."""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._all_data: list[dict] = []
        self._start_time: Optional[float] = None

        # IDs dos controles ASP.NET (descobertos dinamicamente)
        self._dropdown_selector: Optional[str] = None
        self._table_id: Optional[str] = None

    async def _setup_browser(self) -> None:
        """Inicializa o navegador Playwright."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            args=["--headless=new"] if self.headless else [],
        )
        self._context = await self._browser.new_context(
            user_agent=USER_AGENT,
            viewport=VIEWPORT,
        )
        self._context.set_default_timeout(DEFAULT_TIMEOUT_MS)
        self._page = await self._context.new_page()
        logger.info("Navegador inicializado (headless=%s)", self.headless)

    async def _close_browser(self) -> None:
        """Fecha o navegador e limpa recursos."""
        if self._page:
            await self._page.close()
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        logger.info("Navegador fechado")

    async def _screenshot(self, name: str) -> None:
        """Salva screenshot para debug."""
        os.makedirs(DEBUG_DIR, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(DEBUG_DIR, f"{ts}_{name}.png")
        try:
            await self._page.screenshot(path=path, full_page=True)
            logger.debug("Screenshot salvo: %s", path)
        except Exception as e:
            logger.warning("Falha ao salvar screenshot: %s", e)

    async def _retry(self, coro_func, description: str, *args, **kwargs):
        """Executa uma coroutine com retry e backoff exponencial."""
        last_exc = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                return await coro_func(*args, **kwargs)
            except Exception as exc:
                last_exc = exc
                wait = RETRY_BACKOFF_BASE ** attempt
                logger.warning(
                    "[Tentativa %d/%d] %s falhou: %s. Aguardando %ds...",
                    attempt, MAX_RETRIES, description, exc, wait,
                )
                await self._screenshot(f"retry_{description}_{attempt}")
                if attempt < MAX_RETRIES:
                    await asyncio.sleep(wait)
        raise last_exc

    async def check_robots_txt(self) -> None:
        """Verifica e loga o conteúdo do robots.txt."""
        try:
            response = await self._page.goto(ROBOTS_URL, wait_until="domcontentloaded")
            if response and response.ok:
                content = await self._page.content()
                # Extrair texto do body
                text = await self._page.inner_text("body")
                logger.info("=== robots.txt ===\n%s\n==================", text.strip())
            else:
                status = response.status if response else "sem resposta"
                logger.warning("robots.txt não acessível (status: %s)", status)
        except Exception as e:
            logger.warning("Não foi possível verificar robots.txt: %s", e)

    async def _navigate_to_page(self) -> None:
        """Navega até a página de consulta de sanções."""
        logger.info("Navegando para %s", SANCOES_URL)
        await self._page.goto(SANCOES_URL, wait_until="domcontentloaded")
        await self._page.wait_for_load_state("networkidle")
        logger.info("Página carregada com sucesso")

    async def discover_controls(self) -> None:
        """Descobre os IDs reais dos controles ASP.NET na página.

        Identifica o dropdown de tipo de sanção e a tabela de resultados.
        """
        html = await self._page.content()

        # Descobrir dropdown
        selects = await self._page.query_selector_all("select")
        for sel in selects:
            sel_id = await sel.get_attribute("id")
            sel_name = await sel.get_attribute("name")
            logger.info("Dropdown encontrado: id=%s, name=%s", sel_id, sel_name)
            if sel_id:
                self._dropdown_selector = f"#{sel_id}"
                break

        if not self._dropdown_selector:
            # Tentar por seletor parcial comum
            common_ids = [
                "select[id*='TipoSancao']",
                "select[id*='ddl']",
                "select[id*='Sancao']",
                "select",
            ]
            for sel_css in common_ids:
                elem = await self._page.query_selector(sel_css)
                if elem:
                    sel_id = await elem.get_attribute("id")
                    self._dropdown_selector = f"#{sel_id}" if sel_id else sel_css
                    break

        logger.info("Seletor do dropdown: %s", self._dropdown_selector)

        # Tentar descobrir ID da tabela (pode não existir antes da seleção)
        tables = await self._page.query_selector_all("table[id]")
        for t in tables:
            t_id = await t.get_attribute("id")
            if t_id and ("grid" in t_id.lower() or "gv" in t_id.lower()):
                self._table_id = t_id
                logger.info("Tabela encontrada: id=%s", t_id)
                break

    async def get_sanction_types(self) -> list[dict]:
        """Extrai os tipos de sanção do dropdown."""
        html = await self._page.content()
        dropdown_id = None
        if self._dropdown_selector and self._dropdown_selector.startswith("#"):
            dropdown_id = self._dropdown_selector[1:]
        options = extract_dropdown_options(html, dropdown_id)
        logger.info("Tipos de sanção encontrados: %d", len(options))
        for opt in options:
            logger.info("  - [%s] %s", opt["value"], opt["text"])
        return options

    async def _wait_for_postback(self) -> None:
        """Aguarda o postback ASP.NET completar."""
        await asyncio.sleep(DELAY_AFTER_SELECT)
        try:
            await self._page.wait_for_load_state("networkidle", timeout=DEFAULT_TIMEOUT_MS)
        except Exception:
            # networkidle pode não funcionar perfeitamente; tentar domcontentloaded
            await self._page.wait_for_load_state("domcontentloaded")
            await asyncio.sleep(2)

    async def _discover_table_id(self) -> Optional[str]:
        """Tenta descobrir o ID da tabela após postback."""
        if self._table_id:
            elem = await self._page.query_selector(f"#{self._table_id}")
            if elem:
                return self._table_id

        # Procurar tabelas com id que pareçam GridView
        tables = await self._page.query_selector_all("table[id]")
        for t in tables:
            t_id = await t.get_attribute("id")
            if not t_id:
                continue
            # Filtrar tabelas internas de layout
            rows = await t.query_selector_all("tr")
            if len(rows) > 1:
                ths = await t.query_selector_all("th")
                if ths:
                    self._table_id = t_id
                    logger.info("Tabela de dados descoberta: id=%s", t_id)
                    return t_id

        return self._table_id

    async def _extract_current_page_data(self) -> list[dict]:
        """Extrai os dados da tabela visível na página atual."""
        html = await self._page.content()

        await self._discover_table_id()
        table = extract_table_from_html(html, self._table_id)
        if not table:
            logger.debug("Nenhuma tabela encontrada na página atual")
            return []

        headers = parse_table_headers(table)
        if not headers:
            logger.warning("Cabeçalhos da tabela não encontrados")
            return []

        rows = parse_table_rows(table, headers)
        logger.debug("Extraídos %d registros da página atual", len(rows))
        return rows

    async def _navigate_pagination(self, tipo_text: str) -> list[dict]:
        """Navega por todas as páginas de paginação e coleta dados."""
        all_rows = []

        # Extrair dados da primeira página
        rows = await self._extract_current_page_data()
        all_rows.extend(rows)

        html = await self._page.content()
        pag_info = extract_pagination_info(html, self._table_id)

        if not pag_info["has_pagination"]:
            logger.info(
                "[%s] Sem paginação. Total: %d registros",
                tipo_text, len(all_rows),
            )
            return all_rows

        logger.info(
            "[%s] Paginação detectada: página %d, total estimado: %d",
            tipo_text, pag_info["current_page"], pag_info["total_pages"],
        )

        # Navegar pelas páginas restantes
        visited_pages = {pag_info["current_page"]}
        max_iterations = 200  # segurança contra loop infinito

        for _ in range(max_iterations):
            html = await self._page.content()
            pag_info = extract_pagination_info(html, self._table_id)

            # Encontrar próxima página não visitada
            next_page = None
            for pl in sorted(pag_info["page_links"], key=lambda x: x["page_number"]):
                if pl["page_number"] not in visited_pages and not pl["is_current"]:
                    next_page = pl["page_number"]
                    break

            if next_page is None:
                # Verificar se existe "..." ou link para avançar
                # Em GridViews, pode haver "..." como elipses para mais páginas
                has_ellipsis = await self._check_for_ellipsis_pagination()
                if has_ellipsis:
                    await self._click_ellipsis_link()
                    await self._wait_for_postback()
                    await asyncio.sleep(DELAY_BETWEEN_PAGES)

                    rows = await self._extract_current_page_data()
                    html = await self._page.content()
                    pag_info = extract_pagination_info(html, self._table_id)
                    current = pag_info["current_page"]
                    if current in visited_pages:
                        break
                    visited_pages.add(current)
                    all_rows.extend(rows)
                    logger.info(
                        "[%s] Página %d: +%d registros (total parcial: %d)",
                        tipo_text, current, len(rows), len(all_rows),
                    )
                    continue
                else:
                    break

            # Clicar no link da próxima página
            await self._click_page_link(next_page)
            await self._wait_for_postback()
            await asyncio.sleep(DELAY_BETWEEN_PAGES)

            rows = await self._extract_current_page_data()
            all_rows.extend(rows)
            visited_pages.add(next_page)

            logger.info(
                "[%s] Página %d: +%d registros (total parcial: %d)",
                tipo_text, next_page, len(rows), len(all_rows),
            )

        logger.info(
            "[%s] Paginação concluída. Total: %d registros em %d páginas",
            tipo_text, len(all_rows), len(visited_pages),
        )
        return all_rows

    async def _check_for_ellipsis_pagination(self) -> bool:
        """Verifica se existe link '...' na paginação (para mais páginas)."""
        try:
            # Procurar em links de paginação
            links = await self._page.query_selector_all("a")
            for link in links:
                text = await link.inner_text()
                if text.strip() == "...":
                    return True
        except Exception:
            pass
        return False

    async def _click_ellipsis_link(self) -> None:
        """Clica no link '...' da paginação."""
        links = await self._page.query_selector_all("a")
        for link in links:
            text = await link.inner_text()
            if text.strip() == "...":
                await link.click()
                return

    async def _click_page_link(self, page_number: int) -> None:
        """Clica no link de uma página específica na paginação."""
        # Tentar encontrar o link com o número da página
        # Em GridViews, os links de paginação são <a> com texto numérico
        # que chamam __doPostBack

        # Abordagem 1: Procurar <a> com texto exato
        links = await self._page.query_selector_all("a")
        for link in links:
            text = (await link.inner_text()).strip()
            if text == str(page_number):
                href = await link.get_attribute("href")
                if href and "__doPostBack" in (href or ""):
                    await link.click()
                    return

        # Abordagem 2: Usar JavaScript diretamente
        # Tentar extrair o argumento __doPostBack do link
        html = await self._page.content()
        import re
        pattern = rf"__doPostBack\('([^']+)','Page\${page_number}'\)"
        match = re.search(pattern, html)
        if match:
            event_target = match.group(1)
            logger.debug(
                "Usando __doPostBack para página %d: target=%s",
                page_number, event_target,
            )
            await self._page.evaluate(
                f"__doPostBack('{event_target}', 'Page${page_number}')"
            )
            return

        # Abordagem 3: Clicar no link pelo texto
        try:
            await self._page.click(f"a:text-is('{page_number}')")
        except Exception as e:
            logger.warning("Não foi possível navegar para página %d: %s", page_number, e)

    async def scrape_sanction_type(self, option: dict) -> list[dict]:
        """Extrai todos os dados de um tipo de sanção específico."""
        value = option["value"]
        text = option["text"]
        logger.info("=" * 60)
        logger.info("Extraindo dados para: %s (value=%s)", text, value)
        logger.info("=" * 60)

        # Selecionar o tipo no dropdown
        await self._page.select_option(self._dropdown_selector, value=value)
        await self._wait_for_postback()

        # Verificar se há resultados
        html = await self._page.content()
        if check_no_results(html):
            logger.info("[%s] Nenhum registro encontrado", text)
            return []

        # Verificar se a tabela apareceu
        await self._discover_table_id()
        table = extract_table_from_html(html, self._table_id)
        if not table:
            logger.info("[%s] Tabela não encontrada após seleção", text)
            await self._screenshot(f"no_table_{value}")
            return []

        # Extrair dados de todas as páginas
        rows = await self._navigate_pagination(text)

        # Adicionar coluna tipo_sancao
        for row in rows:
            row["tipo_sancao"] = text

        logger.info("[%s] Total de registros extraídos: %d", text, len(rows))
        return rows

    def _save_partial(self) -> None:
        """Salva resultados parciais em CSV."""
        if not self._all_data:
            return
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        df = pd.DataFrame(self._all_data)
        df.to_csv(PARTIAL_CSV, index=False, encoding="utf-8-sig")
        logger.debug("Resultados parciais salvos: %d registros", len(self._all_data))

    def export_results(self) -> None:
        """Exporta todos os dados coletados para CSV, JSON e Excel."""
        if not self._all_data:
            logger.warning("Nenhum dado para exportar")
            return

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        df = pd.DataFrame(self._all_data)

        # Limpeza
        df = df.map(lambda x: x.strip() if isinstance(x, str) else x)
        df.dropna(how="all", inplace=True)
        df.reset_index(drop=True, inplace=True)

        # Tentar normalizar colunas de data
        date_cols = [
            col for col in df.columns
            if any(kw in col.lower() for kw in ["data", "date", "dt", "inicio", "fim", "vigencia"])
        ]
        for col in date_cols:
            try:
                df[col] = pd.to_datetime(
                    df[col], dayfirst=True, format="mixed", errors="coerce"
                ).dt.strftime("%Y-%m-%d")
            except Exception:
                pass  # Manter original se não conseguir converter

        # CSV
        df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
        logger.info("CSV salvo: %s", OUTPUT_CSV)

        # JSON
        df.to_json(OUTPUT_JSON, orient="records", force_ascii=False, indent=2)
        logger.info("JSON salvo: %s", OUTPUT_JSON)

        # Excel
        try:
            with pd.ExcelWriter(OUTPUT_EXCEL, engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name="Sancoes")
                # Formatação básica do cabeçalho
                ws = writer.sheets["Sancoes"]
                for col_cells in ws.iter_cols(min_row=1, max_row=1):
                    for cell in col_cells:
                        cell.font = cell.font.copy(bold=True)
                # Auto-ajustar largura das colunas
                for col in ws.columns:
                    max_length = 0
                    col_letter = col[0].column_letter
                    for cell in col:
                        try:
                            length = len(str(cell.value)) if cell.value else 0
                            max_length = max(max_length, length)
                        except Exception:
                            pass
                    adjusted = min(max_length + 2, 50)
                    ws.column_dimensions[col_letter].width = adjusted
            logger.info("Excel salvo: %s", OUTPUT_EXCEL)
        except Exception as e:
            logger.error("Falha ao salvar Excel: %s", e)

        # Remover parcial se final foi salvo com sucesso
        if os.path.exists(PARTIAL_CSV):
            os.remove(PARTIAL_CSV)

    def log_statistics(self) -> None:
        """Loga estatísticas finais da extração."""
        if not self._all_data:
            logger.info("Nenhum dado extraído")
            return

        df = pd.DataFrame(self._all_data)
        total = len(df)
        elapsed = time.time() - self._start_time if self._start_time else 0

        logger.info("=" * 60)
        logger.info("ESTATÍSTICAS FINAIS")
        logger.info("=" * 60)
        logger.info("Total de registros: %d", total)
        logger.info("Tempo total: %.1f segundos (%.1f minutos)", elapsed, elapsed / 60)
        logger.info("-" * 40)
        logger.info("Registros por tipo de sanção:")
        if "tipo_sancao" in df.columns:
            for tipo, count in df["tipo_sancao"].value_counts().items():
                logger.info("  %-40s %d", tipo, count)
        logger.info("=" * 60)

    async def run(
        self,
        dry_run: bool = False,
        tipo_filter: Optional[str] = None,
    ) -> None:
        """Executa o scraper completo.

        Args:
            dry_run: Se True, apenas lista os tipos de sanção sem extrair.
            tipo_filter: Se fornecido, extrai apenas o tipo cujo texto contenha
                         essa string (case-insensitive).
        """
        self._start_time = time.time()
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        os.makedirs(DEBUG_DIR, exist_ok=True)

        try:
            await self._setup_browser()

            # Verificar robots.txt
            await self.check_robots_txt()

            # Navegar até a página
            await self._retry(
                self._navigate_to_page,
                "navegacao_principal",
            )
            await self._screenshot("pagina_inicial")

            # Descobrir controles
            await self.discover_controls()

            if not self._dropdown_selector:
                logger.error("Dropdown de tipo de sanção não encontrado!")
                await self._screenshot("dropdown_nao_encontrado")
                return

            # Listar tipos de sanção
            sanction_types = await self.get_sanction_types()

            if not sanction_types:
                logger.error("Nenhum tipo de sanção encontrado no dropdown!")
                await self._screenshot("tipos_nao_encontrados")
                return

            if dry_run:
                logger.info("=== MODO DRY-RUN ===")
                logger.info(
                    "Tipos de sanção disponíveis (%d):", len(sanction_types)
                )
                for i, opt in enumerate(sanction_types, 1):
                    logger.info("  %d. [%s] %s", i, opt["value"], opt["text"])
                logger.info("Dry-run concluído. Nenhum dado extraído.")
                return

            # Filtrar por tipo se especificado
            if tipo_filter:
                filtered = [
                    opt for opt in sanction_types
                    if tipo_filter.lower() in opt["text"].lower()
                ]
                if not filtered:
                    logger.error(
                        "Nenhum tipo de sanção corresponde ao filtro '%s'",
                        tipo_filter,
                    )
                    logger.info("Tipos disponíveis:")
                    for opt in sanction_types:
                        logger.info("  - %s", opt["text"])
                    return
                sanction_types = filtered
                logger.info(
                    "Filtro aplicado: %d tipo(s) selecionado(s)", len(filtered)
                )

            # Extrair dados para cada tipo
            for i, option in enumerate(sanction_types, 1):
                logger.info(
                    "\n>>> Processando tipo %d/%d: %s",
                    i, len(sanction_types), option["text"],
                )

                try:
                    rows = await self._retry(
                        self.scrape_sanction_type,
                        f"extracao_{option['value']}",
                        option,
                    )
                    self._all_data.extend(rows)
                    self._save_partial()
                except Exception as e:
                    logger.error(
                        "Falha ao extrair tipo '%s' após %d tentativas: %s",
                        option["text"], MAX_RETRIES, e,
                    )
                    await self._screenshot(f"erro_tipo_{option['value']}")
                    # Renavegar para a página caso tenha ficado em estado inconsistente
                    try:
                        await self._navigate_to_page()
                        await self.discover_controls()
                    except Exception:
                        pass

                # Delay entre tipos
                if i < len(sanction_types):
                    logger.debug("Aguardando %ds antes do próximo tipo...", DELAY_BETWEEN_TYPES)
                    await asyncio.sleep(DELAY_BETWEEN_TYPES)

            # Exportar e logar resultados
            self.export_results()
            self.log_statistics()

        finally:
            await self._close_browser()
