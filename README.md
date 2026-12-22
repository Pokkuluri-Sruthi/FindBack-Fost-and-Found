# Intelligent Lost-and-Found Platform

A runnable MVP built with FastAPI, SQLite, and a simple HTML/CSS/JavaScript frontend.

## Features
- Register and log in using bearer tokens (demo authentication).
- Create lost/found item reports with descriptions, category, date and location.
- Upload item images.
- Find candidate matches using weighted text/category/location similarity.
- Submit claims and review them as the report owner.
- Basic admin-style report listing.

## Run
1. Python 3.10+
2. `python -m venv .venv`
3. Activate the environment.
4. `pip install -r requirements.txt`
5. `uvicorn app.main:app --reload`
6. Open(https://findback-lost-and-found.onrender.com/)

The SQLite database and uploads directory are created automatically.
This is a college-project MVP, not a production identity or ownership-verification service.
