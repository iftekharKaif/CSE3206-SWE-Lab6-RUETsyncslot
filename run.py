"""Start the development server:  python run.py  ->  http://127.0.0.1:5000"""
import logging

from app import create_app

logging.basicConfig(level=logging.INFO)
app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
