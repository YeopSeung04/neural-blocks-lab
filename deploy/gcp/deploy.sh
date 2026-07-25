#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
ENV_FILE="${1:-}"

if [[ -n "$ENV_FILE" ]]; then
  if [[ ! -f "$ENV_FILE" ]]; then
    echo "Environment file does not exist: $ENV_FILE" >&2
    exit 1
  fi
  # shellcheck disable=SC1090
  source "$ENV_FILE"
fi

required_variables=(
  GCP_PROJECT_ID
  GCP_REGION
  GCP_ARTIFACT_REPOSITORY
  GCP_IMAGE_NAME
  GCP_API_SERVICE
  GCP_WORKER_POOL
  GCP_MIGRATION_JOB
  GCP_RUNTIME_SERVICE_ACCOUNT
  GCP_VPC_NETWORK
  GCP_VPC_SUBNET
  GCP_CLOUD_SQL_CONNECTION
  NBL_PUBLIC_BASE_URL
  GCP_DATABASE_URL_SECRET
  GCP_REDIS_URL_SECRET
  GCP_JOB_PAYLOAD_KEY_SECRET
  GCP_MFA_KEY_SECRET
  GCP_METRICS_TOKEN_SECRET
)

for name in "${required_variables[@]}"; do
  if [[ -z "${!name:-}" ]]; then
    echo "Required variable is empty: $name" >&2
    exit 1
  fi
done

if [[ "$NBL_PUBLIC_BASE_URL" != https://* ]]; then
  echo "NBL_PUBLIC_BASE_URL must use HTTPS." >&2
  exit 1
fi

for command_name in gcloud docker git; do
  command -v "$command_name" >/dev/null || {
    echo "$command_name is required." >&2
    exit 1
  }
done

gcloud config set project "$GCP_PROJECT_ID" >/dev/null

secret_names=(
  "$GCP_DATABASE_URL_SECRET" \
  "$GCP_REDIS_URL_SECRET" \
  "$GCP_JOB_PAYLOAD_KEY_SECRET" \
  "$GCP_MFA_KEY_SECRET" \
  "$GCP_METRICS_TOKEN_SECRET"
)
if [[ -n "${GCP_SMTP_PASSWORD_SECRET:-}" ]]; then
  secret_names+=("$GCP_SMTP_PASSWORD_SECRET")
fi

for secret_name in "${secret_names[@]}"; do
  if ! gcloud secrets versions list "$secret_name" \
    --filter "state=ENABLED" \
    --limit 1 \
    --format "value(name)" | grep -q .; then
    echo "Secret has no enabled version: $secret_name" >&2
    exit 1
  fi
done

image_tag="${GCP_IMAGE_TAG:-$(git -C "$ROOT_DIR" rev-parse --short=12 HEAD)}"
registry_host="${GCP_REGION}-docker.pkg.dev"
image_uri="$registry_host/$GCP_PROJECT_ID/$GCP_ARTIFACT_REPOSITORY/$GCP_IMAGE_NAME:$image_tag"

gcloud auth print-access-token | docker login \
  -u oauth2accesstoken \
  --password-stdin "https://$registry_host"
docker build --platform linux/amd64 -t "$image_uri" "$ROOT_DIR"
docker push "$image_uri"

common_secret_bindings=(
  "NBL_DATABASE_URL=$GCP_DATABASE_URL_SECRET:latest"
  "NBL_REDIS_URL=$GCP_REDIS_URL_SECRET:latest"
  "NBL_JOB_PAYLOAD_KEY=$GCP_JOB_PAYLOAD_KEY_SECRET:latest"
)
api_secret_bindings=(
  "${common_secret_bindings[@]}"
  "NBL_MFA_KEY=$GCP_MFA_KEY_SECRET:latest"
  "NBL_METRICS_TOKEN=$GCP_METRICS_TOKEN_SECRET:latest"
)
worker_secret_bindings=("${common_secret_bindings[@]}")

if [[ -n "${GCP_SMTP_PASSWORD_SECRET:-}" ]]; then
  api_secret_bindings+=(
    "NBL_SMTP_PASSWORD=$GCP_SMTP_PASSWORD_SECRET:latest"
  )
  worker_secret_bindings+=(
    "NBL_SMTP_PASSWORD=$GCP_SMTP_PASSWORD_SECRET:latest"
  )
fi

api_secret_csv="$(IFS=,; echo "${api_secret_bindings[*]}")"
worker_secret_csv="$(IFS=,; echo "${worker_secret_bindings[*]}")"
runtime_env=(
  "NBL_BASE_URL=$NBL_PUBLIC_BASE_URL"
  "NBL_JOB_MODE=redis"
  "NBL_SECURE_COOKIES=1"
  "NBL_EXPOSE_DEV_TOKENS=0"
  "NBL_SMTP_HOST=${NBL_SMTP_HOST:-}"
  "NBL_SMTP_PORT=${NBL_SMTP_PORT:-587}"
  "NBL_SMTP_USER=${NBL_SMTP_USER:-}"
  "NBL_SMTP_FROM=${NBL_SMTP_FROM:-}"
  "NBL_SMTP_TLS=${NBL_SMTP_TLS:-1}"
)
runtime_env_csv="$(IFS=,; echo "${runtime_env[*]}")"

gcloud run jobs deploy "$GCP_MIGRATION_JOB" \
  --image "$image_uri" \
  --region "$GCP_REGION" \
  --service-account "$GCP_RUNTIME_SERVICE_ACCOUNT" \
  --command python \
  --args migrate.py \
  --set-secrets "NBL_DATABASE_URL=$GCP_DATABASE_URL_SECRET:latest" \
  --set-cloudsql-instances "$GCP_CLOUD_SQL_CONNECTION" \
  --network "$GCP_VPC_NETWORK" \
  --subnet "$GCP_VPC_SUBNET" \
  --vpc-egress private-ranges-only \
  --cpu 1 \
  --memory 512Mi \
  --max-retries 1 \
  --task-timeout 10m \
  --quiet

gcloud run jobs execute "$GCP_MIGRATION_JOB" \
  --region "$GCP_REGION" \
  --wait

gcloud run deploy "$GCP_API_SERVICE" \
  --image "$image_uri" \
  --region "$GCP_REGION" \
  --service-account "$GCP_RUNTIME_SERVICE_ACCOUNT" \
  --allow-unauthenticated \
  --set-env-vars "$runtime_env_csv" \
  --set-secrets "$api_secret_csv" \
  --set-cloudsql-instances "$GCP_CLOUD_SQL_CONNECTION" \
  --network "$GCP_VPC_NETWORK" \
  --subnet "$GCP_VPC_SUBNET" \
  --vpc-egress private-ranges-only \
  --cpu 1 \
  --memory 1Gi \
  --concurrency 40 \
  --min 0 \
  --max 10 \
  --timeout 300 \
  --startup-probe "httpGet.path=/api/health,httpGet.port=8080,periodSeconds=3,failureThreshold=20" \
  --quiet

gcloud run worker-pools deploy "$GCP_WORKER_POOL" \
  --image "$image_uri" \
  --region "$GCP_REGION" \
  --service-account "$GCP_RUNTIME_SERVICE_ACCOUNT" \
  --command python \
  --args job_worker.py \
  --instances 1 \
  --set-env-vars "$runtime_env_csv" \
  --set-secrets "$worker_secret_csv" \
  --set-cloudsql-instances "$GCP_CLOUD_SQL_CONNECTION" \
  --network "$GCP_VPC_NETWORK" \
  --subnet "$GCP_VPC_SUBNET" \
  --vpc-egress private-ranges-only \
  --cpu 1 \
  --memory 512Mi \
  --quiet

service_url="$(
  gcloud run services describe "$GCP_API_SERVICE" \
    --region "$GCP_REGION" \
    --format "value(status.url)"
)"

echo "Deployment complete."
echo "Image: $image_uri"
echo "Cloud Run URL: $service_url"
echo "Configured public base URL: $NBL_PUBLIC_BASE_URL"
