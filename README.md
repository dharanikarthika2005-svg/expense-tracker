# Personal Expense Tracker

A full-stack web application for tracking personal income and expenses, with user authentication, CRUD operations, and a monthly summary chart.

## Features
- **User auth**: register, login, logout (passwords hashed with SHA-256)
- **Add / Edit / Delete** transactions (Income or Expense) with category, amount, date, and note
- **Dashboard** with running totals (income, expense, balance)
- **Monthly bar chart** using Chart.js — visualizes income vs expense per month
- **REST endpoint** (`/api/monthly`) that returns aggregated monthly data as JSON
- SQLite backend with proper foreign key relationships

## Tech Stack
Python · Flask · SQLite · HTML · CSS · JavaScript · Chart.js

## Run
```bash
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000 in your browser.

## Schema
```
users        → id (PK), username (UNIQUE), password
transactions → id (PK), user_id (FK), type, category, amount, note, date
```

## Project Structure
```
expense-tracker/
├── app.py              # Flask routes + DB logic
├── requirements.txt
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── add.html
│   └── edit.html
└── static/
    └── style.css
```
