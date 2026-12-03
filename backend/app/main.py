from fastapi import FastAPI

app = FastAPI(title="Pamba Flood API")

@app.get("/health")
def health():
    return {"status": "ok"}

# TODO: /gauges, /forecast/{gauge_id}, /flood-extent/{event_id}, /alerts
