# Manifestes Kubernetes (cible recueil TP F3)

Compose reste la démo portable. Ces YAML montrent **comment** l’API passe
à plusieurs replicas : probes, ressources, scrape Prometheus et rolling
update sans indisponibilité. Le secret ne vit jamais dans Git.

```bash
# Image locale puis (cluster kind / minikube) :
docker build -f api/Dockerfile -t retail-api:local .
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/api.yaml
```

Le Secret `retail-pg` n’est pas dans Git. Exemple :

```bash
kubectl create secret generic retail-pg \
  --from-literal=PGHOST=postgres \
  --from-literal=PGPORT=5432 \
  --from-literal=PGDATABASE=retail \
  --from-literal=PGUSER=retail \
  --from-literal=PGPASSWORD=...
```

La CI de déploiement publie `ghcr.io/<organisation>/retail-api:<git-sha>`, puis
déploie sur l'environnement GitHub `staging`. Elle requiert le secret GitHub
`KUBE_CONFIG_DATA` (kubeconfig encodé en base64) et le Secret Kubernetes
`retail-pg` préalablement créé dans le namespace `retail`. Si l'image GHCR est
privée, créer aussi le secret `ghcr-pull` de type `docker-registry` et le
référencer avec un jeton GitHub ayant le droit `read:packages`. Un rollback est
possible avec `kubectl rollout undo deployment/retail-api -n retail`.

Par défaut le job de déploiement est ignoré, sans mettre le pipeline en échec.
Quand le cluster est prêt, créer la variable GitHub
`DEPLOY_STAGING_ENABLED=true` : les pushs sur `main` déploieront alors
automatiquement en staging.

Airflow et MinIO en K8s = charts officiels, hors scope du TP. L’argument
à tenir : **l’API n’a pas d’état** ; scaler = replicas. Le warehouse, lui,
ne se clone pas à la légère.
