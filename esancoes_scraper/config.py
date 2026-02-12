"""
Configurações e constantes do scraper de e-Sanções BEC/SP.
"""

import os

# ── URLs ─────────────────────────────────────────────────────────────────────
BASE_URL = "https://www.bec.sp.gov.br"
SANCOES_URL = (
    "https://www.bec.sp.gov.br/sancoes_ui/aspx/"
    "ConsultaAdministrativaTipoSancao.aspx"
)
ROBOTS_URL = "https://www.bec.sp.gov.br/robots.txt"

# ── Navegador ────────────────────────────────────────────────────────────────
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36 "
    "(Bot de pesquisa academica - scraper educacional)"
)
VIEWPORT = {"width": 1920, "height": 1080}
DEFAULT_TIMEOUT_MS = 30_000  # 30 segundos

# ── Delays (segundos) ───────────────────────────────────────────────────────
DELAY_BETWEEN_PAGES = 2       # entre páginas de paginação
DELAY_BETWEEN_TYPES = 3       # entre tipos de sanção
DELAY_AFTER_SELECT = 1        # após selecionar no dropdown

# ── Retry ────────────────────────────────────────────────────────────────────
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2        # 2s, 4s, 8s

# ── Diretórios de saída ─────────────────────────────────────────────────────
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "output")
DEBUG_DIR = os.path.join(PROJECT_DIR, "debug")

# ── Arquivos de saída ───────────────────────────────────────────────────────
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "sancoes_bec_sp.csv")
OUTPUT_JSON = os.path.join(OUTPUT_DIR, "sancoes_bec_sp.json")
OUTPUT_EXCEL = os.path.join(OUTPUT_DIR, "sancoes_bec_sp.xlsx")
PARTIAL_CSV = os.path.join(OUTPUT_DIR, "sancoes_bec_sp_parcial.csv")
