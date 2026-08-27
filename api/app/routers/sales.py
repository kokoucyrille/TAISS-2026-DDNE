from fastapi import APIRouter, HTTPException

from app.dependencies import sales_service
from app.services.sales import AucuneVenteError

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/sales/summary")
def sales_summary():
    try:
        return sales_service().summary()
    except AucuneVenteError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/sales/by-store")
def sales_by_store():
    return sales_service().by_store()


@router.get("/sales/by-product")
def sales_by_product():
    return sales_service().by_product()


@router.get("/sales/metrics")
def sales_metrics():
    """CA, transactions, panier moyen, rejets, CA magasin, CA produit."""
    try:
        return sales_service().metrics()
    except AucuneVenteError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
