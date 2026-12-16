FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY riyadh_livability ./riyadh_livability

EXPOSE 8000

CMD ["uvicorn", "riyadh_livability.api:app", "--host", "0.0.0.0", "--port", "8000"]
