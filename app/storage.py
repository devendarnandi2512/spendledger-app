import os
import json
import csv
import io
import re
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

DEFAULT_CATEGORIES = [
    "Housing", "Transportation", "Food", "Utilities",
    "Insurance", "Medical & Healthcare", "Savings, Investing, & Debt Payments",
    "Personal Spending", "Recreation & Entertainment", "Miscellaneous",
    "Salary", "Investments", "Gifts", "Other Income"
]

def sanitize_category(cat: str) -> str:
    cleaned = re.sub(r'[^a-zA-Z0-9 &,_/.-]', '', cat).strip()
    if not cleaned:
        raise ValueError("Invalid category name")
    return cleaned

class RecurringExpense(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    amount: float
    currency: str = "usd"
    tags: List[str] = Field(default_factory=list)
    category: str
    startDate: str  # ISO string
    interval: str  # daily, weekly, monthly, yearly
    occurrences: int = 0

class Expense(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    recurringID: Optional[str] = ""
    name: str
    tags: List[str] = Field(default_factory=list)
    category: str
    amount: float
    currency: str = "usd"
    date: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class AppConfig(BaseModel):
    categories: List[str] = Field(default_factory=lambda: list(DEFAULT_CATEGORIES))
    currency: str = "usd"
    startDate: int = 1
    recurringExpenses: List[RecurringExpense] = Field(default_factory=list)

class JSONStorage:
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.config_path = os.path.join(self.data_dir, "config.json")
        self.expenses_path = os.path.join(self.data_dir, "expenses.json")
        self._init_files()

    def _init_files(self):
        if not os.path.exists(self.config_path):
            cfg = AppConfig()
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(cfg.model_dump(), f, indent=4)
        if not os.path.exists(self.expenses_path):
            with open(self.expenses_path, "w", encoding="utf-8") as f:
                json.dump({"expenses": []}, f, indent=4)

    def get_config(self) -> AppConfig:
        with open(self.config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return AppConfig(**data)

    def save_config(self, cfg: AppConfig):
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(cfg.model_dump(), f, indent=4)

    def get_categories(self) -> List[str]:
        return self.get_config().categories

    def update_categories(self, categories: List[str]):
        cfg = self.get_config()
        cleaned = [sanitize_category(c) for c in categories]
        cfg.categories = cleaned
        self.save_config(cfg)

    def get_currency(self) -> str:
        return self.get_config().currency

    def update_currency(self, currency: str):
        cfg = self.get_config()
        cfg.currency = currency
        self.save_config(cfg)

    def get_start_date(self) -> int:
        return self.get_config().startDate

    def update_start_date(self, start_date: int):
        cfg = self.get_config()
        cfg.startDate = start_date
        self.save_config(cfg)

    def get_expenses(self) -> List[Dict[str, Any]]:
        with open(self.expenses_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("expenses", [])

    def save_expenses(self, expenses: List[Dict[str, Any]]):
        with open(self.expenses_path, "w", encoding="utf-8") as f:
            json.dump({"expenses": expenses}, f, indent=4)

    def add_expense(self, expense: Expense) -> Expense:
        expenses = self.get_expenses()
        exp_dict = expense.model_dump()
        expenses.append(exp_dict)
        self.save_expenses(expenses)
        return expense

    def update_expense(self, exp_id: str, updated: Expense) -> Expense:
        expenses = self.get_expenses()
        found = False
        new_list = []
        for e in expenses:
            if e.get("id") == exp_id:
                u_dict = updated.model_dump()
                u_dict["id"] = exp_id
                new_list.append(u_dict)
                found = True
            else:
                new_list.append(e)
        if not found:
            raise KeyError("Expense not found")
        self.save_expenses(new_list)
        updated.id = exp_id
        return updated

    def delete_expense(self, exp_id: str):
        expenses = self.get_expenses()
        new_list = [e for e in expenses if e.get("id") != exp_id]
        self.save_expenses(new_list)

    def delete_multiple_expenses(self, exp_ids: List[str]):
        id_set = set(exp_ids)
        expenses = self.get_expenses()
        new_list = [e for e in expenses if e.get("id") not in id_set]
        self.save_expenses(new_list)

    def get_recurring_expenses(self) -> List[RecurringExpense]:
        return self.get_config().recurringExpenses

    def add_recurring_expense(self, re_exp: RecurringExpense) -> RecurringExpense:
        cfg = self.get_config()
        cfg.recurringExpenses.append(re_exp)
        self.save_config(cfg)
        return re_exp

    def update_recurring_expense(self, re_id: str, updated: RecurringExpense, update_all: bool = False):
        cfg = self.get_config()
        updated.id = re_id
        cfg.recurringExpenses = [updated if r.id == re_id else r for r in cfg.recurringExpenses]
        self.save_config(cfg)

    def delete_recurring_expense(self, re_id: str, remove_all: bool = False):
        cfg = self.get_config()
        cfg.recurringExpenses = [r for r in cfg.recurringExpenses if r.id != re_id]
        self.save_config(cfg)
        if remove_all:
            expenses = self.get_expenses()
            new_list = [e for e in expenses if e.get("recurringID") != re_id]
            self.save_expenses(new_list)
