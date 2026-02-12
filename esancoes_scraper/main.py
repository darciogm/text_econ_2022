#!/usr/bin/env python3
"""
e-Sanções BEC/SP Scraper — Entry point.

Extrai dados de sanções administrativas do sistema e-Sanções da
Bolsa Eletrônica de Compras do Estado de São Paulo.

Uso:
    python main.py                      # Extração completa
    python main.py --dry-run            # Apenas listar tipos de sanção
    python main.py --tipo "Suspensão"   # Filtrar por tipo específico
    python main.py --no-headless        # Executar com navegador visível
"""

import argparse
import asyncio
import logging
import sys
import os

# Garantir que o diretório do projeto esteja no path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scraper import ESancoesScraper


def setup_logging(verbose: bool = False) -> None:
    """Configura logging estruturado para console e arquivo."""
    level = logging.DEBUG if verbose else logging.INFO

    fmt = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    # Handler para console
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(logging.Formatter(fmt, datefmt=datefmt))

    # Handler para arquivo
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "scraper.log")

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(fmt, datefmt=datefmt))

    # Configurar root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    # Reduzir verbosidade de bibliotecas externas
    logging.getLogger("playwright").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def parse_args() -> argparse.Namespace:
    """Parseia argumentos da linha de comando."""
    parser = argparse.ArgumentParser(
        description=(
            "Scraper de sanções administrativas do e-Sanções BEC/SP. "
            "Extrai dados da Bolsa Eletrônica de Compras do Estado de São Paulo."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exemplos:\n"
            "  python main.py                      # Extração completa\n"
            "  python main.py --dry-run             # Listar tipos de sanção\n"
            '  python main.py --tipo "Suspensão"    # Filtrar por tipo\n'
            "  python main.py --no-headless -v      # Modo visível + verbose\n"
        ),
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Apenas lista os tipos de sanção sem extrair dados.",
    )
    parser.add_argument(
        "--tipo",
        type=str,
        default=None,
        help=(
            "Filtra por tipo de sanção (busca parcial, case-insensitive). "
            'Ex: --tipo "Suspensão"'
        ),
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Executa o navegador em modo visível (útil para debug).",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Ativa logging detalhado (debug).",
    )

    return parser.parse_args()


async def async_main(args: argparse.Namespace) -> None:
    """Entry point assíncrono."""
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("e-Sanções BEC/SP Scraper")
    logger.info("=" * 60)
    logger.info("Modo: %s", "DRY-RUN" if args.dry_run else "EXTRAÇÃO")
    if args.tipo:
        logger.info("Filtro de tipo: %s", args.tipo)
    logger.info("Headless: %s", not args.no_headless)

    scraper = ESancoesScraper(headless=not args.no_headless)
    await scraper.run(dry_run=args.dry_run, tipo_filter=args.tipo)


def main() -> None:
    """Entry point síncrono."""
    args = parse_args()
    setup_logging(verbose=args.verbose)

    try:
        asyncio.run(async_main(args))
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Execução interrompida pelo usuário")
        sys.exit(1)
    except Exception as e:
        logging.getLogger(__name__).exception("Erro fatal: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
