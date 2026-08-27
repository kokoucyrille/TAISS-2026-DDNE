"""API des indicateurs de vente — lecture seule sur le warehouse.

Couches : routers (HTTP) → services (cas d'usage) → port domaine → adapter SQL.
Les contrats GET /sales/* restent ceux de l'enonce TP F3.
"""

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from starlette.requests import Request

from app.observability import REQUESTS, exposition
from app.routers import chat, sales

app = FastAPI(
    title="Retail Sales API",
    version="2.0.0",
    description="Indicateurs Gold + agent conversationnel (bonus recueil TP F3).",
)
app.include_router(sales.router)
app.include_router(chat.router)


@app.middleware("http")
async def compter_requetes(request: Request, call_next):
    response = await call_next(request)
    chemin = request.url.path
    if chemin != "/metrics":
        REQUESTS.labels(request.method, chemin, str(response.status_code)).inc()
    return response


@app.get("/", include_in_schema=False)
def accueil():
    return RedirectResponse("/chat")


@app.get("/metrics", include_in_schema=False)
def metrics():
    return exposition()
