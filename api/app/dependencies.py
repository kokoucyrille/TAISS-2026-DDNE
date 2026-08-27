"""Composition root : FastAPI ne choisit pas Postgres, il injecte le port."""

from functools import lru_cache

from app.adapters.postgres import PostgresSalesRepository
from app.config import pg_params
from app.services.chat import RetailChatbot
from app.services.sales import SalesService


@lru_cache(maxsize=1)
def sales_service() -> SalesService:
    return SalesService(PostgresSalesRepository(pg_params()))


def chatbot() -> RetailChatbot:
    return RetailChatbot(sales_service())
