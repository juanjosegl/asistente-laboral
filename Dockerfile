FROM node:24-slim AS sitio
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
COPY evals/resultados.json /app/evals/
RUN npm run build

FROM python:3.14-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY --from=sitio /app/frontend/dist frontend/dist
USER nobody
# Render pone el puerto en PORT y la dirección de cada visitante en X-Forwarded-For.
CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-10000} --forwarded-allow-ips '*'"]
