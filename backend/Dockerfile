FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY published_catalogue.sql ./
RUN python -c "import sqlite3, pathlib; db=sqlite3.connect('published.db'); db.executescript(pathlib.Path('published_catalogue.sql').read_text()); db.close()" && chmod 444 published.db
USER 65534:65534
CMD ["sh", "-c", "exec uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]

