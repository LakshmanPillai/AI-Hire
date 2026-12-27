FROM node:24-bookworm-slim AS web
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000
WORKDIR /app
COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 studio
COPY server/ server/
COPY ml/models ml/models
COPY requirements-behavior.txt .
RUN if [ -f ml/models/behavior_model.pkl ]; then pip install --no-cache-dir -r requirements-behavior.txt; fi
COPY --from=web /build/dist frontend/dist
COPY test_app.py .
USER studio
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=8s --start-period=30s CMD python -c "import urllib.request,os; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/health',timeout=6)"
CMD ["sh","-c","exec python -m uvicorn server.main:app --host 0.0.0.0 --port \"$PORT\" --no-access-log"]
