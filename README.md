# Global Economic Impact Analysis

[![Verify](https://github.com/freechie/global-economic-impact-analysis/actions/workflows/verify.yml/badge.svg)](https://github.com/freechie/global-economic-impact-analysis/actions/workflows/verify.yml)

**[View the Live Interactive Report →](https://global-economic-impact-analysis.vercel.app)** · [Open the Jupyter Notebook](Global%20Economic%20Impact%20Analysis.ipynb)

An analysis of World Bank GDP data (1960–2025) comparing current US dollars against constant 2015 US dollars to separate real output contractions from exchange-rate effects, track major economy trajectories, and evaluate an ARIMA(1, 1, 1) forecast.

## Key Findings

- **86.5× nominal growth:** World nominal GDP rose from \$1.37 trillion in 1960 to \$118.35 trillion in 2025.
- **2015 was a dollar year, not a recession:** Current-dollar World GDP fell 5.5% in 2015, but constant 2015 dollars grew +3.1%. By contrast, 2009 (-5.2% current, -1.3% real) and 2020 (-2.7% current, -2.9% real) were real contractions.
- **China's rise:** China grew from 6.1% of U.S. GDP in 1990 to 63.4% in 2025, passing Japan in 2010.
- **ARIMA(1, 1, 1) forecast:** Expanding one-step backtests (2013–2025) achieved 3.804% MAPE, beating the previous-year naive baseline (4.574%). The 2035 median projection is \$172.50 trillion (95% interval: \$75T–\$398T).

## Charts

![World nominal GDP in current US dollars, 1960 to 2025](docs/previews/world-gdp-trend.png)
*Current-dollar World GDP. 2015 is the largest drop and is marked FX.*

![World GDP annual percent change, current US dollars vs constant 2015 dollars](docs/previews/gdp-nominal-vs-real.png)
*2015: current -5.5%, constant 2015 +3.1%. 2009 and 2020 fall in both series.*

![Nominal GDP for the United States, China, Japan, Germany, and India, log scale](docs/previews/selected-gdp-trajectories.png)
*China passes Japan in 2010 (1960 is a World Bank current-dollar artifact).*

![Largest current-dollar GDP in 2025, countries only](docs/previews/gdp-latest-ranking.png)
*Top economies in 2025 (World Bank aggregates excluded).*

![ARIMA(1, 1, 1) one-step backtest vs last year's World GDP, 2013 to 2025](docs/previews/gdp-arima-backtest.png)
*ARIMA MAPE 3.804% vs. previous-year baseline 4.574%.*

![Ten-year World GDP projection, ARIMA(1, 1, 1) median and 95% interval](docs/previews/gdp-arima-projection.png)
*Median \$172.50 trillion in 2035 (95% interval: \$75T–\$398T).*

## Quick Start

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/) (Python 3.13 pinned in `uv.lock`).

```bash
uv sync --locked --dev
make verify   # rebuild data profile, execute notebook, run tests & release scan
make site     # build static interactive site into site/index.html
```

Open the notebook locally:

```bash
uv run jupyter lab "Global Economic Impact Analysis.ipynb"
```

## Data, Credits & License

- **Data:** World Bank Open Data — [GDP (current US$)](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD) and [GDP (constant 2015 US$)](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD), licensed under [CC BY 4.0](https://datacatalog.worldbank.org/public-licenses#cc-by). See [`data/README.md`](data/README.md) for the table contract.
- **Credits:** Data wrangling, modeling, and interactive visualization by **John Molina** (inspired by a data science final project on COVID-19 market movements).
- **License:** Code is [MIT](LICENSE); World Bank data remains CC BY 4.0.
