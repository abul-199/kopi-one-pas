"""Jalankan di laptop: python run.py  ->  buka http://localhost:5000"""
from api.index import app

if __name__ == "__main__":
    app.run(debug=True, port=5000)
