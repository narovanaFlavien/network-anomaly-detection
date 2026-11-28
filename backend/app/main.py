from fastapi import FastAPI

app = FastAPI(
    title="Network Anomaly Detection - Test"
)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "message": "FastAPI fonctionne correctement"
    }