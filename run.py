"""Entry point untuk `python run.py` dan `flask --app app run`."""

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Debug mengikuti FLASK_DEBUG (default mati). Werkzeug debugger tidak
    # boleh menyala tanpa diminta karena membuka konsol interaktif.
    app.run()
