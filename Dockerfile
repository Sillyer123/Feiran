FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml

RUN pip install -U pip && \
    pip install -e .

COPY feiran /app/feiran

EXPOSE 8080

ENV PYTHONUNBUFFERED=1

CMD ["uvicorn", "feiran.app:app", "--host", "0.0.0.0", "--port", "8080"]
