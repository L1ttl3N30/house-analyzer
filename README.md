# Housing Analyzer Web App – Paste → Parse → Compare → Weighted Score

Local-first, offline-capable Flask app to collect, parse, and compare real estate listings.
You paste text from posts/chats, the app parses basic fields, lets you edit them, rate each
property, and adjust weights for a final score.

## 1. Tech Stack

- Python 3.10+
- Flask
- Flask-SQLAlchemy (SQLite)
- Flask-WTF / WTForms
- Jinja2 templates
- Pure HTML/CSS/vanilla JS (no external CDNs, no external APIs)

Everything runs locally by default.

## 2. Project Structure

```text
housing_analyzer/
  app.py
  config.py
  database.py
  models.py
  forms.py
  parsing.py
  scoring.py
  templates/
    base.html
    index.html
    entries.html
    entry_detail.html
    weights.html
    summary.html
  static/
    style.css
    main.js
  requirements.txt
  README.md


## 3. Setup
cd housing_analyzer

python -m venv venv
# Linux/macOS
source venv/bin/activate
# Windows (PowerShell)
# .\venv\Scripts\Activate.ps1
pip install -r requirements.txt


on first run, the app automatically creates all tables, if you want to reset completely:
rm housing.db  # optional reset


run the app:
cd housing_analyzer
export FLASK_APP=app.py          # Linux/macOS
# set FLASK_APP=app.py           # Windows PowerShell

python app.py
# or:
# flask run --host=0.0.0.0 --port=5000
go  to 127.0.0.1:5000


