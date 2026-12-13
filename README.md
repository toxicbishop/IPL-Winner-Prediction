# IPL Winner Prediction System

[![CI](https://github.com/toxicbishop/IPL-Winner-Prediction/actions/workflows/ci.yml/badge.svg)](https://github.com/toxicbishop/IPL-Winner-Prediction/actions/workflows/ci.yml)
[![Docker Image CI/CD](https://github.com/toxicbishop/IPL-Winner-Prediction/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/toxicbishop/IPL-Winner-Prediction/actions/workflows/docker-publish.yml)
![Python](https://img.shields.io/badge/Python-3.12.x-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)
![Dataset](https://img.shields.io/badge/Dataset-Cricsheet-20BEFF)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Platform](https://img.shields.io/badge/platform-Docker%20%7C%20Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)

### Temporal ML · Dynamic Modeling · Probability-Based Forecasting

---

## Project Overview
This is a technical implementation of a dynamic machine learning system designed to model team strength and simulate IPL 2026 outcomes. The project focuses on **Strict Temporal Feature Engineering** to eliminate data leakage and captures the high-scoring, volatile trends of the modern "Impact Player" era.

### UI Previews
![Win Probability Breakdown](public/assets/Win-probability.png)
*Win Probability Distribution across the 2026 tournament cycle.*

![Feature Intelligence](public/assets/Why.png)
*Explaining the "Why" behind team rankings via heuristic signaling.*

![Match Forecast](public/assets/Forcast.png)
*Upcoming match predictions and venue-specific win probabilities.*

### Core Methodology
- **Temporal Feature Engineering**: Models are trained on chronological snapshots, ensuring features like "team form" only use data available before the match date.
- **Ball-by-Ball Analytics**: Derives granular signals (Powerplay SR, Death Over Economy, Boundary Percentage) to track evolving team performance.
- **Probabilistic Forecasting**: Uses a calibrated XGBoost model to estimate win probabilities, followed by a 5,000-iteration Monte Carlo simulation of the tournament structure.
- **Model-Informed Insights**: Generates qualitative justifications for rankings by surfacing the underlying performance metrics (heuristics) driving the model's output.

---

## Technical Architecture
- **Dynamic Ingestion Pipeline**: Processes raw Cricsheet JSON data (currently synced up to April 23, 2026).
- **Heuristic Confidence Scoring**: Confidence levels (High/Medium/Low) are derived from probability separation and model certainty thresholds.
- **Trend Modeling**: Tracks shifts in tournament win probability across data snapshots to reflect current momentum.
- **Calibrated Estimates**: Employs Isotonic regression to ensure model probabilities correspond to real-world outcomes.

---

## Performance & Accuracy
- **Model Stability**: Maintains ~56–60% accuracy on the 2024/2026 seasons (which are historically stochastic due to record-breaking scores).
- **Net Gain**: **+6.7%** improvement over the baseline (momentum-only) model.
- **Signal Discovery**: Successfully surfaces the critical impact of "Powerplay Wickets" and "Death Over Efficiency" in the 2026 meta.

---

## Installation & Quick Start

### Prerequisites
- **Python 3.10 – 3.12** (recommended: 3.11 or 3.12)
- **Node.js 20+** and **npm**
- **GNU Make** (optional, required for `make` targets)

<details>
<summary>Install prerequisites by OS (Windows, macOS, Linux)</summary>

#### Windows (PowerShell)
```powershell
# Using winget
winget install Python.Python.3.12
winget install OpenJS.NodeJS.LTS
winget install GnuWin32.Make

# Or using Scoop
scoop install python nodejs make
```
> Restart your terminal after installing so `python`, `node`, `npm`, and `make` are on `PATH`.

#### macOS (Homebrew)
```bash
xcode-select --install          # provides make & build tools
brew install python@3.12 node
```

#### Linux (Ubuntu / Debian)
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nodejs npm make
```

#### Linux (Fedora / RHEL)
```bash
sudo dnf install -y python3 python3-pip nodejs npm make
```

</details>

---

### Option 1: One-Command Local Demo (Recommended — Windows, macOS, Linux)

```bash
# 1. Clone the repository
git clone https://github.com/toxicbishop/IPL-Winner-Prediction.git
cd IPL-Winner-Prediction

# 2. Install backend (.venv) and frontend (node_modules) dependencies
make install

# 3. Start all local services (FastAPI + React/Vite + MLflow UI)
make demo
```

Once running, open:
- **Dashboard (Frontend)**: http://localhost:3000
- **API Docs (FastAPI Swagger)**: http://localhost:8000/docs
- **MLflow Tracking UI**: http://localhost:5001

Press `Ctrl+C` to cleanly stop all services. You can customize ports with `BACKEND_PORT=8000 FRONTEND_PORT=3000 MLFLOW_PORT=5001 make demo`.

<details>
<summary>Other Make commands</summary>

| Command | Description |
| :--- | :--- |
| `make install` / `make setup` | Create `.venv` and install Python + Node dependencies |
| `make demo` | Run FastAPI backend (`:8000`), Vite frontend (`:3000`), and MLflow UI (`:5001`) together |
| `make backend` | Run only the FastAPI backend server |
| `make frontend` | Run only the React + Vite dev server |
| `make mlflow` | Run only the MLflow Tracking UI |
| `make pipeline` | Run the full ML pipeline (`setup` → `train` → `predict` → `visualize`) |
| `make test` | Run backend `pytest` suite |
| `make lint` | Run `ruff` linter on backend code |
| `make build` | Build production frontend bundle (`dist/`) |
| `make docker-up` / `make docker-down` | Start / stop Docker Compose stack |

</details>

---

### Option 2: Manual Setup (Without `make`)

#### Windows (PowerShell)
```powershell
# Backend setup
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r server/requirements.txt
pip install -e ./server --no-deps

# Frontend setup (from repo root)
npm install

# Run all services locally (or run backend & frontend in separate terminals)
python server/scripts/run_demo.py
```

#### macOS / Linux (Bash / Zsh)
```bash
# Backend setup
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r server/requirements.txt
pip install -e ./server --no-deps

# Frontend setup (from repo root)
npm install

# Run all services locally (or run backend & frontend in separate terminals)
python server/scripts/run_demo.py
```

<details>
<summary>Running services in separate terminals or executing the ML pipeline manually</summary>

```bash
# Terminal 1 — FastAPI Backend (port 8000)
cd server
uvicorn server:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — React + Vite Dashboard (port 3000)
npm run dev

# Optional: Re-run the ML data/training/prediction pipeline
cd server
python main.py --mode setup
python main.py --mode train
python main.py --mode predict
```

</details>

---

### Option 3: Docker Compose
```bash
docker compose up --build
```

---

## Live Snapshots (As of May 23, 2026)
| Rank | Team | Win Prob | Trend | Confidence | Key Signal |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **RCB** | 22.50% | +3.05% | High | Table Toppers, Strong NRR |
| 2 | **GT** | 20.10% | +2.10% | High | Qualified, Squad Depth |
| 3 | **SRH** | 18.70% | +0.91% | High | 9 Wins, Aggressive Batting |
| 4 | RR | 14.20% | +0.50% | Medium | Fighting for 4th Spot |
| - | CSK | 0.00% | -0.51% | Eliminated | Out of Playoff Contention |
| - | MI | 0.00% | -0.27% | Eliminated | Out of Playoff Contention |
| - | LSG | 0.00% | -1.50% | Eliminated | Out of Playoff Contention |

> **Last Updated**: May 23, 2026  
> **Data Coverage**: Matches till May 23, 2026  
> **Method**: Temporal XGBoost + MC Simulation  

---

## Important Considerations
This system is a research project designed to demonstrate advanced ML engineering patterns. Cricket is a stochastic sport with high variance; these predictions represent probabilistic estimates based on historical patterns and should not be treated as deterministic certainties.

---
*Created by [toxicbishop](https://github.com/toxicbishop) — ML Engineering Portfolio*
