# Raccourcis TP F3 — Retail Data Pipeline (inspire de demo-airflow).

SHELL := /bin/bash
COMPOSE := docker compose
AIRFLOW := $(COMPOSE) exec -T airflow-scheduler airflow

ifneq (,$(wildcard .env))
include .env
export
endif

.DEFAULT_GOAL := aide
.PHONY: aide up down logs logs-airflow check test reset lancer dag-run \
        psql total demo-fichier nifi nifi-reset chat prune migrate

aide:
	@echo ""
	@echo "  TP F3 : Retail Data Pipeline"
	@echo "  ---------------------------"
	@grep -hE '^[a-z-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | sed 's/:.*## /|/' | awk -F'|' '{printf "  \033[1m%-18s\033[0m %s\n", $$1, $$2}'
	@echo ""

up: ## Demarre toute la chaine
ifeq ($(OS),Windows_NT)
	@if not exist .env copy .env.example .env >NUL
	@if not exist data\travail mkdir data\travail
	@if not exist airflow\logs mkdir airflow\logs
else
	@test -f .env || cp .env.example .env
	@mkdir -p data/travail airflow/logs && chmod -R 777 data/travail airflow/logs
endif
	$(COMPOSE) up -d --build
	@echo ""
	@echo "Pret dans ~2 min (NiFi est lent) : make check"
	@echo "NiFi : https://localhost:$(PORT_NIFI)/nifi  ($(NIFI_USERNAME) / voir .env)"

down: ## Arrete tout, garde les donnees
	$(COMPOSE) down

logs: ## Suit les journaux
	$(COMPOSE) logs -f --tail=50

logs-airflow: ## Suit le scheduler
	$(COMPOSE) logs -f airflow-scheduler

check: ## Verifie que tout est pret
	@bash scripts/check.sh

test: ## Tests de transformation et du chatbot, hors conteneur
	@docker run --rm -v "$(PWD)":/app -w /app python:3.12-slim \
	  sh -c "pip install --quiet pytest && python -m pytest tests/ -q"

chat: ## URL du chatbot indicateurs
	@echo "http://localhost:$(PORT_API)/chat"

reset: ## Vide le warehouse (faits, dimensions, journal), garde le schema
	@$(COMPOSE) exec -T postgres psql -U $(POSTGRES_USER) -d $(POSTGRES_DB) \
	  -v ON_ERROR_STOP=1 \
	  -c "TRUNCATE fact_sales, journal_chargements, dim_date, dim_store, dim_product, dim_customer RESTART IDENTITY CASCADE;" \
	  -c "INSERT INTO dim_customer (nk_customer, nom, prenom, segment, ville) VALUES ('UNKNOWN', 'Client', 'Inconnu', 'Inconnu', NULL) ON CONFLICT (nk_customer) DO NOTHING;" \
	  -c "REFRESH MATERIALIZED VIEW v_sales_summary; REFRESH MATERIALIZED VIEW v_sales_by_store; REFRESH MATERIALIZED VIEW v_sales_by_product;"
	@echo "Warehouse vide (tables + vues Grafana). Recharge : make lancer"

migrate: ## Applique les migrations SQL idempotentes
	@$(COMPOSE) exec -T postgres psql -U $(POSTGRES_USER) -d $(POSTGRES_DB) \
	  -f /docker-entrypoint-initdb.d/03_operations.sql
	@echo "Migrations appliquees."

lancer: ## Declenche le DAG retail_sales
	$(AIRFLOW) dags trigger retail_sales

dag-run: lancer ## Synonyme de lancer

psql: ## Shell SQL warehouse
	$(COMPOSE) exec postgres psql -U $(POSTGRES_USER) -d $(POSTGRES_DB)

total: ## Nombre de ventes chargees
	@$(COMPOSE) exec -T postgres psql -U $(POSTGRES_USER) -d $(POSTGRES_DB) \
	  -t -c "SELECT count(*) || ' ventes' FROM fact_sales;"

demo-fichier: ## Copie un 4e jour pour la demo vendredi (sans changer le code)
	@test -f data/landing/transactions/sales_2026_08_03.csv
	@python3 -c "from pathlib import Path; s=Path('data/landing/transactions/sales_2026_08_03.csv').read_text(); Path('data/landing/transactions/sales_2026_08_04.csv').write_text(s.replace('2026-08-03','2026-08-04').replace('S00','T00'))"
	@echo "Fichier ajoute : data/landing/transactions/sales_2026_08_04.csv"
	@echo "Declenchez : make lancer"

nifi: ## Ouvre l'URL NiFi (HTTPS, certificat auto-signe)
	@echo "https://localhost:$(PORT_NIFI)/nifi"
	@echo "Identifiants : $(NIFI_USERNAME) / $(NIFI_PASSWORD)"
	@echo "Certificat auto-signe : Avance > Continuer vers localhost"
	@echo "Flux a construire : docs/nifi.md"

nifi-reset: ## Recree NiFi (volume conf) pour reappliquer admin / mot de passe .env
	$(COMPOSE) stop nifi
	docker volume rm $$(docker volume ls -q --filter name=nifi-conf) 2>/dev/null || true
	$(COMPOSE) up -d nifi
	@echo "Attendre ~2 min puis : https://localhost:$(PORT_NIFI)/nifi"
	@echo "Login : $(NIFI_USERNAME) / $(NIFI_PASSWORD)"

prune: ## Supprime les images Docker sans nom (dangling)
	docker image prune -f
