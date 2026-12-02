import os
import csv
import io
from typing import List, Optional
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request, Response, UploadFile, File, Query, status
from fastapi.responses import HTMLResponse, PlainTextResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.storage import JSONStorage, Expense, RecurringExpense, sanitize_category

DATA_DIR = os.environ.get("STORAGE_URL", "/app/data" if os.path.exists("/app") else "./data")
storage = JSONStorage(DATA_DIR)

TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "internal", "web", "templates")

app = FastAPI(title="SpendLedger", version="1.0.0")

@app.get("/healthz")
@app.head("/healthz")
def healthz():
    return {"status": "ok"}

@app.head("/")
def head_root():
    return Response(status_code=200)

# Version
@app.get("/version", response_class=PlainTextResponse)
def get_version():
    return "v1.0.0"

# UI Routes
@app.get("/", response_class=HTMLResponse)
def get_dashboard():
    index_path = os.path.join(TEMPLATES_DIR, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/table", response_class=HTMLResponse)
def get_table():
    table_path = os.path.join(TEMPLATES_DIR, "table.html")
    with open(table_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/settings", response_class=HTMLResponse)
def get_settings():
    settings_path = os.path.join(TEMPLATES_DIR, "settings.html")
    with open(settings_path, "r", encoding="utf-8") as f:
        return f.read()

# Config Endpoints
@app.get("/config")
def get_config():
    return storage.get_config()

@app.get("/categories")
def get_categories():
    return storage.get_categories()

@app.put("/categories/edit")
def update_categories(categories: List[str]):
    try:
        storage.update_categories(categories)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/currency")
def get_currency():
    return storage.get_currency()

@app.put("/currency/edit")
def update_currency(currency: str):
    storage.update_currency(currency)
    return {"status": "success"}

@app.get("/startdate")
def get_startdate():
    return storage.get_start_date()

@app.put("/startdate/edit")
def update_startdate(start_date: int):
    storage.update_start_date(start_date)
    return {"status": "success"}

# Expenses
@app.put("/expense")
def add_expense(expense: Expense):
    saved = storage.add_expense(expense)
    return saved

@app.get("/expenses")
def get_expenses():
    return storage.get_expenses()

@app.put("/expense/edit")
def edit_expense(expense: Expense, id: str = Query(...)):
    try:
        updated = storage.update_expense(id, expense)
        return updated
    except KeyError:
        raise HTTPException(status_code=404, detail="Expense not found")

@app.delete("/expense/delete")
def delete_expense(id: str = Query(...)):
    storage.delete_expense(id)
    return {"status": "success"}

class DeleteMultiplePayload(BaseModel):
    ids: List[str]

@app.delete("/expenses/delete")
def delete_multiple_expenses(payload: DeleteMultiplePayload):
    storage.delete_multiple_expenses(payload.ids)
    return {"status": "success"}

# Recurring Expenses
@app.get("/recurring-expenses")
def get_recurring_expenses():
    return storage.get_recurring_expenses()

@app.put("/recurring-expense", status_code=status.HTTP_201_CREATED)
def add_recurring_expense(re_exp: RecurringExpense):
    created = storage.add_recurring_expense(re_exp)
    return created

@app.put("/recurring-expense/edit")
def update_recurring_expense(re_exp: RecurringExpense, id: str = Query(...), updateAll: bool = Query(False)):
    storage.update_recurring_expense(id, re_exp, updateAll)
    return {"status": "success"}

@app.delete("/recurring-expense/delete")
def delete_recurring_expense(id: str = Query(...), removeAll: bool = Query(False)):
    storage.delete_recurring_expense(id, removeAll)
    return {"status": "success"}

# Import / Export
@app.get("/export/csv")
def export_csv():
    expenses = storage.get_expenses()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Name", "Category", "Amount", "Date", "Tags"])
    for e in expenses:
        writer.writerow([
            e.get("id", ""),
            e.get("name", ""),
            e.get("category", ""),
            f"{float(e.get('amount', 0)):.2f}",
            e.get("date", ""),
            ",".join(e.get("tags", [])) if isinstance(e.get("tags"), list) else ""
        ])
    output.seek(0)
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=expenses.csv"}
    )

@app.post("/import/csv")
async def import_csv(file: UploadFile = File(...)):
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if len(rows) < 2:
        raise HTTPException(status_code=400, detail="CSV must contain header and at least one data row")

    header = [c.strip().lower() for c in rows[0]]
    col_map = {col: idx for idx, col in enumerate(header)}
    required = ["name", "category", "amount", "date"]
    for req in required:
        if req not in col_map:
            raise HTTPException(status_code=400, detail=f"Missing required column: {req}")

    name_idx = col_map["name"]
    cat_idx = col_map["category"]
    amt_idx = col_map["amount"]
    date_idx = col_map["date"]
    id_idx = col_map.get("id")
    tags_idx = col_map.get("tags")

    count = 0
    for row in rows[1:]:
        if len(row) <= max(name_idx, cat_idx, amt_idx, date_idx):
            continue
        try:
            amt = float(row[amt_idx])
            tags = [t.strip() for t in row[tags_idx].split(",")] if tags_idx is not None and len(row) > tags_idx and row[tags_idx] else []
            exp = Expense(
                id=row[id_idx] if id_idx is not None and len(row) > id_idx and row[id_idx] else None,
                name=row[name_idx].strip(),
                category=row[cat_idx].strip(),
                amount=amt,
                date=row[date_idx].strip(),
                tags=tags
            )
            storage.add_expense(exp)
            count += 1
        except Exception:
            continue

    return {"status": "success", "imported": count}

# Static file serving
static_files = [
    "functions.js", "manifest.json", "sw.js", "style.css",
    "favicon.ico", "favicon.png", "chart.min.js", "fa.min.css"
]
for s in static_files:
    file_path = os.path.join(TEMPLATES_DIR, s)
    if os.path.exists(file_path):
        @app.get(f"/{s}")
        def serve_file(path=file_path):
            return FileResponse(path)

# Static directories
pwa_dir = os.path.join(TEMPLATES_DIR, "pwa")
if os.path.exists(pwa_dir):
    app.mount("/pwa", StaticFiles(directory=pwa_dir), name="pwa")

webfonts_dir = os.path.join(TEMPLATES_DIR, "webfonts")
if os.path.exists(webfonts_dir):
    app.mount("/webfonts", StaticFiles(directory=webfonts_dir), name="webfonts")


