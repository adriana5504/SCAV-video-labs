FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY practice1.py .

EXPOSE 8000

CMD ["uvicorn", "practice1:app", "--host", "0.0.0.0", "--port", "8000"]

## practice1:app means: find the Python module named practice1 and use the FastAPI object called app defined inside it.
