"""Metriques Prometheus — lag metier et trafic, pas du vanity."""

from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest
from starlette.responses import Response

REQUESTS = Counter(
    "retail_api_requests_total",
    "Requetes HTTP",
    ["method", "path", "status"],
)
CHAT_QUESTIONS = Counter(
    "retail_chat_questions_total",
    "Questions chatbot",
    ["intent"],
)


def exposition() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
