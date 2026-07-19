"""
run.py

Entry point for local development. In a real production deploy this'd
be fronted by gunicorn + nginx, but for running locally/demoing:

    python run.py
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
