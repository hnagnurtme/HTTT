FROM python:3.11-slim
WORKDIR /srv/ai-gateway
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py schemas.py providers.py ./
COPY tests ./tests
EXPOSE 8090
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8090"]
