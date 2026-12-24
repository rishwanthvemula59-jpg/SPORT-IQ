FROM python:3.11-slim

WORKDIR /app

COPY requirements-deploy.txt .
RUN pip install --no-cache-dir -r requirements-deploy.txt

COPY . .

# Prepare authentic IPL 2026 data & train ML models during image build
RUN python -m scripts.setup_data && python -m scripts.train_models

EXPOSE 7860
CMD ["sh", "-c", "gunicorn app:server --bind 0.0.0.0:${PORT:-7860} --workers 1 --threads 4 --timeout 120"]
