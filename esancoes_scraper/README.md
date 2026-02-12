# e-Sanções BEC/SP Scraper

Scraper para extração de dados de sanções administrativas do sistema
[e-Sanções](https://www.bec.sp.gov.br/sancoes_ui/aspx/ConsultaAdministrativaTipoSancao.aspx)
da Bolsa Eletrônica de Compras do Estado de São Paulo (BEC/SP).

## Instalação

```bash
# Instalar dependências Python
pip install -r requirements.txt

# Instalar navegador Chromium para o Playwright
playwright install chromium
```

**Requisitos:** Python 3.10+

## Uso

```bash
# Extração completa de todos os tipos de sanção
python main.py

# Apenas listar os tipos de sanção disponíveis (sem extrair dados)
python main.py --dry-run

# Extrair apenas um tipo de sanção específico
python main.py --tipo "Suspensão"

# Modo visível (navegador aberto) com logging detalhado
python main.py --no-headless -v
```

### Argumentos CLI

| Argumento       | Descrição                                              |
|-----------------|--------------------------------------------------------|
| `--dry-run`     | Lista os tipos de sanção sem extrair dados             |
| `--tipo TEXTO`  | Filtra por tipo (busca parcial, case-insensitive)      |
| `--no-headless` | Executa o navegador em modo visível                    |
| `-v, --verbose` | Ativa logging detalhado (nível DEBUG)                  |

## Saída

Os dados são salvos na pasta `output/`:

| Arquivo                  | Formato | Descrição                         |
|--------------------------|---------|-----------------------------------|
| `sancoes_bec_sp.csv`    | CSV     | UTF-8 com BOM (compatível Excel)  |
| `sancoes_bec_sp.json`   | JSON    | Array de registros                |
| `sancoes_bec_sp.xlsx`   | Excel   | Com cabeçalhos formatados         |
| `scraper.log`           | Texto   | Log completo da execução          |

Screenshots de debug são salvos em `debug/` em caso de erros.

## Estrutura do Projeto

```
esancoes_scraper/
├── main.py              # Entry point (CLI com argparse)
├── scraper.py           # Classe ESancoesScraper (navegação + orquestração)
├── parser.py            # Parsing HTML com BeautifulSoup
├── config.py            # Constantes (URLs, delays, timeouts, caminhos)
├── requirements.txt     # Dependências Python
├── README.md            # Este arquivo
├── debug/               # Screenshots de debug (criado automaticamente)
└── output/              # Arquivos de saída (criado automaticamente)
```

## Stack Técnica

- **Playwright** — automação do navegador (Chromium headless)
- **BeautifulSoup4 + lxml** — parsing do HTML das tabelas
- **pandas** — consolidação e exportação dos dados
- **openpyxl** — geração do arquivo Excel

## Notas

- Os dados são públicos, divulgados pelo governo estadual para transparência.
- O scraper respeita delays entre requisições (2s entre páginas, 3s entre tipos).
- O `robots.txt` do site é verificado e logado antes do início da extração.
- O sistema-alvo usa ASP.NET Web Forms com ViewState e postbacks server-side.
