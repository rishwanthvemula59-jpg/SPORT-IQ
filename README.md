# SportIQ — Cricket Performance Intelligence & Smart Team Selection Platform

**Tagline:** *Build teams with data, not assumptions.*

## Overview
SportIQ is a full-stack Python Data Science web application built with **Plotly Dash**, **Dash Mantine Components**, **Scikit-learn**, **Google OR-Tools**, **SQLite**, and **Parquet** using authentic historical **Cricsheet IPL JSON** ball-by-ball records.

## Installation & Setup (macOS / Linux)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.setup_data
python -m scripts.train_models
python -m scripts.verify_project
python -m scripts.prepare_presentation
python app.py
```
Open `http://127.0.0.1:8050` in your browser.

## Running Tests
```bash
pytest tests/test_cricket_engine.py tests/test_optimizer.py
```
