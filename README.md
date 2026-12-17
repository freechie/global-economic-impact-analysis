# Global Economic Impact Analysis

[![Verify](https://github.com/freechie/global-economic-impact-analysis/actions/workflows/verify.yml/badge.svg)](https://github.com/freechie/global-economic-impact-analysis/actions/workflows/verify.yml)

**[View the Live Interactive Report →](https://global-economic-impact-analysis.vercel.app)** · [Open the Jupyter Notebook](Global%20Economic%20Impact%20Analysis.ipynb)

World nominal GDP rose from $1.37 trillion in 1960 to $118.35 trillion in 2025, an 86.5× increase. Comparing current US dollars against constant 2015 US dollars separates exchange-rate movements from real output contractions:

- **2009:** 2009: current -5.2%, constant 2015 -1.3%
- **2015:** 2015: current -5.5%, constant 2015 3.1%
- **2020:** 2020: current -2.7%, constant 2015 -2.9%

2015 is a dollar year, not a recession. 2009 and 2020 are real contractions. China was 6.1% of U.S. GDP in 1990 and 63.4% in 2025; China passed Japan in 2010.

An expanding ARIMA(1, 1, 1) one-step backtest (2013–2025) achieved 3.804% MAPE vs. 4.574% for the previous-year baseline, so a ten-year projection is published: $172.50 trillion median in 2035 (95% interval: $75 trillion to $398 trillion).

## Preview

![World nominal GDP in current US dollars, 1960 to 2025](docs/previews/world-gdp-trend.png)
*Current-dollar World GDP. 2015 is the largest drop and is marked FX.*

![World GDP annual percent change, current US dollars vs constant 2015 dollars](docs/previews/gdp-nominal-vs-real.png)
*2015: current -5.5%, constant 2015 3.1%. 2009 and 2020 fall in both series.*

![Nominal GDP for the United States, China, Japan, Germany, and India, log scale](docs/previews/selected-gdp-trajectories.png)
*China passes Japan in 2010 (1960 is a current-dollar artifact).*

![Largest current-dollar GDP in 2025, countries only](docs/previews/gdp-latest-ranking.png)
*United States, China, Germany, Japan, United Kingdom (World Bank aggregates excluded).*

![ARIMA(1, 1, 1) one-step backtest vs last year's World GDP, 2013 to 2025](docs/previews/gdp-arima-backtest.png)
*ARIMA MAPE 3.804% vs. previous-year baseline 4.574%.*

![Ten-year World GDP projection, ARIMA(1, 1, 1) median and 95% interval](docs/previews/gdp-arima-projection.png)
*Median $172.50 trillion in 2035 (95% interval: $75 trillion to $398 trillion).*

## Quick Start

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/) (Python 3.13 pinned in `uv.lock`).

```bash
uv sync --locked --dev
make verify    # regenerate data/profiles/public-demo, execute notebook, run tests & release scan
make notebook  # rebuild the executed notebook
make site      # build static interactive site into site/index.html
make fetch     # download latest World Bank GDP data
```

Open the notebook locally:

```bash
uv run jupyter lab "Global Economic Impact Analysis.ipynb"
```

## Data, Credits & License

- **Data:** `load_analysis_bundle()` reads `data/profiles/public-demo` (override with `GEIA_DATA_DIR`; see [`data/README.md`](data/README.md)). Public extracts in `data/open/world-bank` come from World Bank Open Data ([current US$](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD) and [constant 2015 US$](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD)), licensed under [CC BY 4.0](https://datacatalog.worldbank.org/public-licenses#cc-by).
- **Credits:** Data wrangling, modeling, and interactive visualization by **John R. Molina** (inspired by a data science final project on COVID-19 market movements).
- **License:** Code is [MIT](LICENSE); World Bank data remains CC BY 4.0.
