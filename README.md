<p align="center">
  <img src="assets/spendledger-logo.png" alt="SpendLedger Logo" width="140" />
</p>

<h1 align="center">SpendLedger</h1>

<p align="center">
  <b>SpendLedger</b> is a clean, lightweight, and modern expense & cashflow tracker built with <b>Python (FastAPI)</b> and a responsive web interface.
</p>

---

## Overview

SpendLedger focuses on speed and simplicity. Rather than overwhelming you with complex multi-account bookkeeping, double-entry ledgers, or tedious budget configurations, SpendLedger gives you an effortless, immediate overview of your monthly cashflow, spending breakdown, and recurring commitments.

It is designed to run self-hosted on your home lab or easily deployed to container platforms like Render, Docker, or Kubernetes.

---

## Features

### Clean Visualizations & Insights
- **Monthly Spending Breakdown**: Interactive pie chart categorizing your expenses. Exclude specific categories (such as Rent) with a single click to see discretionary spending clearly.
- **Cashflow Tracker**: Live summary indicators showing Total Income, Total Expenses, and Net Balance (color-coded for gain/loss).
- **Tabular History**: Chronological table view of all past transactions with quick search, filtering, and delete actions.

### Core Management
- **Quick Logging**: Add expenses and income quickly—only date, category, and amount are required.
- **Recurring Transactions**: Automatically log repeated monthly expenses or income with customizable occurrence limits and start dates.
- **Customizable Categories & Currencies**: Add, remove, and reorder categories. Configure your preferred currency symbol and formatting.
- **Flexible Billing Cycles**: Customize your starting cycle date (e.g., track spending from the 5th to the 4th instead of calendar month).
- **Import & Export**: Export your complete transaction history to standard CSV, or import CSV files from other tools easily.
- **Mobile & Desktop PWA**: Progressive Web App (PWA) support with responsive light and dark themes matching your system preferences.

---

## Tech Stack

- **Backend**: Python 3.11, FastAPI, Uvicorn, Pydantic
- **Frontend**: Clean HTML5, Modern CSS, Vanilla JS, Chart.js, FontAwesome
- **Data Persistence**: JSON document store (default) or PostgreSQL
- **Containerization**: Docker / Podman (rootless-compatible)

---

## Quickstart

### 1. Run with Docker / Podman

```bash
# Build the container image
docker build -t spendledger-app .

# Run the container
docker run -d --name spendledger -p 8080:8080 -v spendledger_data:/app/data spendledger-app
```

Access the application in your browser at [http://localhost:8080](http://localhost:8080).

### 2. Run Directly with uv

This project is managed with [uv](https://docs.astral.sh/uv/) for fast and deterministic dependency management.

```bash
# Clone the repository
git clone https://github.com/devendarnandi2512/spendledger-app.git
cd spendledger-app

# Sync dependencies with uv (creates virtual environment automatically)
uv sync

# Start the server using uv run
uv run uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

---

## Deployment to Render

SpendLedger is pre-configured for one-click Docker deployment on **Render**:

1. Create a new **Web Service** on Render.
2. Connect your GitHub repository: `spendledger-app`.
3. Select **Docker** as the runtime.
4. Render will automatically detect the container port and health check endpoint (`/healthz` and `HEAD /`).
5. Click **Deploy Web Service**.

---

## Application Routes

- **Dashboard**: `/`
- **Table View**: `/table`
- **Settings**: `/settings`
- **Health Check**: `/healthz`
- **Version**: `/version`

---

## Configuration & Environment Variables

SpendLedger works out-of-the-box with zero configuration using local JSON storage in `/app/data`.

For advanced homelab deployments, you can configure the following environment variables:

| Variable | Default | Description |
|---|---|---|
| `PORT` | `8080` | Port for the web server (Render automatically sets this to `10000`). |
| `STORAGE_URL` | `/app/data` | Directory path where `config.json` and `expenses.json` are persisted. |
| `STORAGE_TYPE` | `json` | Storage engine backend (`json` or `postgres`). |

---

## CSV Data Import Format

You can import transactions from your bank or existing tools using a standard CSV with the following headers:
- `name` (Transaction description / note)
- `category` (Matching or new category)
- `amount` (Positive for gain/income, negative for expense)
- `date` (`YYYY-MM-DD` format)
