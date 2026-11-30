from fastapi import FastAPI

app = FastAPI(title="Practice 1 - JPEG as a Service")


@app.get("/health")
def health():
    return {"status": "ok"}

