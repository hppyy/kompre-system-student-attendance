# Runtime image untuk School Student Attendance Management System.
#
# Flask development server dipakai di dalam container; lihat README bagian
# Docker untuk batasannya. Tidak ada secret yang di-bake ke image: SECRET_KEY
# diberikan lewat environment saat `docker run`.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE=/app/instance/attendance.db

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Jangan berjalan sebagai root. /app/instance dimiliki user ini agar named
# volume SQLite mewarisi kepemilikan yang benar saat pertama dipakai.
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/instance \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=3)"

# init-db aman dijalankan berulang. Volume harus dipasang di /app/instance
# agar data SQLite bertahan di luar siklus hidup container.
CMD ["sh", "-c", "flask --app app init-db && exec python -m flask --app app run --host=0.0.0.0 --port=5000"]