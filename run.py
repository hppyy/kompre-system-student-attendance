"""Entry point untuk `python run.py` dan `flask --app app run`."""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
