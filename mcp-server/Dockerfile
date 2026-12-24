FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN mkdir -p /app/data

EXPOSE 8001

# ingest.py retries until Ollama has the embedding model, then indexes docs/.
# The MCP server still starts even if indexing could not complete.
CMD ["sh", "-c", "python ingest.py; exec python server.py"]
