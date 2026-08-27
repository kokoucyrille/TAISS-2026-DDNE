#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
[[ -f .env ]] && set -a && source .env && set +a

VERT=$'\033[32m'; ROUGE=$'\033[31m'; JAUNE=$'\033[33m'; NEUTRE=$'\033[0m'
ECHECS=0

verifier() {
  local libelle="$1"; shift
  if "$@" >/dev/null 2>&1; then
    printf '  %s ok %s  %s\n' "$VERT" "$NEUTRE" "$libelle"
  else
    printf '  %s KO %s  %s\n' "$ROUGE" "$NEUTRE" "$libelle"
    ECHECS=$((ECHECS + 1))
  fi
}

echo
echo "  Verification Retail TP F3"
echo "  -------------------------"

for service in minio postgres airflow-db airflow-webserver airflow-scheduler api grafana nifi; do
  verifier "conteneur $service en marche" \
    bash -c "docker compose ps --status running --services | grep -qx $service"
done

echo
verifier "Airflow repond" \
  bash -c "curl -sf -o /dev/null --max-time 10 http://localhost:${PORT_AIRFLOW}/health"
verifier "MinIO repond" \
  bash -c "curl -sf -o /dev/null --max-time 10 http://localhost:${PORT_MINIO_API}/minio/health/live"
verifier "Grafana repond" \
  bash -c "curl -sf -o /dev/null --max-time 10 http://localhost:${PORT_GRAFANA}/api/health"
verifier "API repond" \
  bash -c "curl -sf -o /dev/null --max-time 10 http://localhost:${PORT_API}/health"
verifier "NiFi repond (HTTPS, ~2 min au premier boot)" \
  bash -c "curl -skf -o /dev/null --max-time 15 https://localhost:${PORT_NIFI}/nifi/"

echo
verifier "table fact_sales presente" \
  bash -c "docker compose exec -T postgres psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -tAc \
    \"SELECT to_regclass('fact_sales') IS NOT NULL\" | grep -qx t"
verifier "DAG retail_sales charge" \
  bash -c "docker compose exec -T airflow-scheduler airflow dags list 2>/dev/null | grep -q retail_sales"

echo
LIGNES=$(docker compose exec -T postgres psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" \
  -tAc "SELECT count(*) FROM fact_sales" 2>/dev/null || echo "?")
echo "  Table fact_sales : ${LIGNES} ligne(s)"
echo

if [[ $ECHECS -eq 0 ]]; then
  printf '  %sTout est pret.%s\n\n' "$VERT" "$NEUTRE"
else
  printf '  %s%d verification(s) en echec.%s\n\n' "$JAUNE" "$ECHECS" "$NEUTRE"
  exit 1
fi
