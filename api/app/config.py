"""Parametres d'execution. Pas de secret en dur : uniquement l'environnement."""

import os


def pg_params() -> dict:
    return {
        "host": os.environ.get("PGHOST", "postgres"),
        "port": int(os.environ.get("PGPORT", "5432")),
        "dbname": os.environ.get("PGDATABASE", "retail"),
        "user": os.environ.get("PGUSER", "retail"),
        "password": os.environ.get("PGPASSWORD", "retail"),
        "connect_timeout": 5,
    }
