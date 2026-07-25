#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${1:-$SCRIPT_DIR/runtime.env}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing environment file: $ENV_FILE" >&2
  echo "Copy runtime.env.example to runtime.env and fill in the project values." >&2
  exit 1
fi

# shellcheck disable=SC1090
source "$ENV_FILE"

required_variables=(
  GCP_PROJECT_ID
  GCP_REGION
  GCP_ARTIFACT_REPOSITORY
  GCP_RUNTIME_SERVICE_ACCOUNT
  GCP_DEPLOY_SERVICE_ACCOUNT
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

command -v gcloud >/dev/null || {
  echo "gcloud CLI is required." >&2
  exit 1
}

runtime_account_id="${GCP_RUNTIME_SERVICE_ACCOUNT%%@*}"
deploy_account_id="${GCP_DEPLOY_SERVICE_ACCOUNT%%@*}"

gcloud config set project "$GCP_PROJECT_ID" >/dev/null
gcloud services enable \
  artifactregistry.googleapis.com \
  iamcredentials.googleapis.com \
  redis.googleapis.com \
  run.googleapis.com \
  secretmanager.googleapis.com \
  serviceusage.googleapis.com \
  sqladmin.googleapis.com \
  sts.googleapis.com

if ! gcloud artifacts repositories describe "$GCP_ARTIFACT_REPOSITORY" \
  --location "$GCP_REGION" >/dev/null 2>&1; then
  gcloud artifacts repositories create "$GCP_ARTIFACT_REPOSITORY" \
    --repository-format docker \
    --location "$GCP_REGION" \
    --description "Neural Blocks Lab container images"
fi

if ! gcloud iam service-accounts describe \
  "$GCP_RUNTIME_SERVICE_ACCOUNT" >/dev/null 2>&1; then
  gcloud iam service-accounts create "$runtime_account_id" \
    --display-name "Neural Blocks runtime"
fi

if ! gcloud iam service-accounts describe \
  "$GCP_DEPLOY_SERVICE_ACCOUNT" >/dev/null 2>&1; then
  gcloud iam service-accounts create "$deploy_account_id" \
    --display-name "Neural Blocks deployer"
fi

for role in \
  roles/cloudsql.client \
  roles/compute.networkUser; do
  gcloud projects add-iam-policy-binding "$GCP_PROJECT_ID" \
    --member "serviceAccount:$GCP_RUNTIME_SERVICE_ACCOUNT" \
    --role "$role" \
    --condition=None >/dev/null
done

for role in \
  roles/artifactregistry.writer \
  roles/cloudsql.viewer \
  roles/compute.networkUser \
  roles/run.admin \
  roles/secretmanager.viewer \
  roles/serviceusage.serviceUsageConsumer; do
  gcloud projects add-iam-policy-binding "$GCP_PROJECT_ID" \
    --member "serviceAccount:$GCP_DEPLOY_SERVICE_ACCOUNT" \
    --role "$role" \
    --condition=None >/dev/null
done

gcloud iam service-accounts add-iam-policy-binding \
  "$GCP_RUNTIME_SERVICE_ACCOUNT" \
  --member "serviceAccount:$GCP_DEPLOY_SERVICE_ACCOUNT" \
  --role roles/iam.serviceAccountUser >/dev/null

secret_names=(
  "$GCP_DATABASE_URL_SECRET"
  "$GCP_REDIS_URL_SECRET"
  "$GCP_JOB_PAYLOAD_KEY_SECRET"
  "$GCP_MFA_KEY_SECRET"
  "$GCP_METRICS_TOKEN_SECRET"
)

if [[ -n "${GCP_SMTP_PASSWORD_SECRET:-}" ]]; then
  secret_names+=("$GCP_SMTP_PASSWORD_SECRET")
fi

for secret_name in "${secret_names[@]}"; do
  if ! gcloud secrets describe "$secret_name" >/dev/null 2>&1; then
    gcloud secrets create "$secret_name" --replication-policy automatic
  fi
  gcloud secrets add-iam-policy-binding "$secret_name" \
    --member "serviceAccount:$GCP_RUNTIME_SERVICE_ACCOUNT" \
    --role roles/secretmanager.secretAccessor >/dev/null
done

if [[ -n "${GITHUB_REPOSITORY:-}" ]]; then
  pool="${GCP_WORKLOAD_IDENTITY_POOL:-github-actions}"
  provider="${GCP_WORKLOAD_IDENTITY_PROVIDER:-github}"
  if ! gcloud iam workload-identity-pools describe "$pool" \
    --location global >/dev/null 2>&1; then
    gcloud iam workload-identity-pools create "$pool" \
      --location global \
      --display-name "GitHub Actions"
  fi
  if ! gcloud iam workload-identity-pools providers describe "$provider" \
    --workload-identity-pool "$pool" \
    --location global >/dev/null 2>&1; then
    gcloud iam workload-identity-pools providers create-oidc "$provider" \
      --workload-identity-pool "$pool" \
      --location global \
      --issuer-uri "https://token.actions.githubusercontent.com" \
      --attribute-mapping \
        "google.subject=assertion.sub,attribute.repository=assertion.repository" \
      --attribute-condition "assertion.repository=='$GITHUB_REPOSITORY'"
  fi

  project_number="$(
    gcloud projects describe "$GCP_PROJECT_ID" \
      --format "value(projectNumber)"
  )"
  principal="principalSet://iam.googleapis.com/projects/$project_number/locations/global/workloadIdentityPools/$pool/attribute.repository/$GITHUB_REPOSITORY"
  gcloud iam service-accounts add-iam-policy-binding \
    "$GCP_DEPLOY_SERVICE_ACCOUNT" \
    --member "$principal" \
    --role roles/iam.workloadIdentityUser >/dev/null

  provider_name="$(
    gcloud iam workload-identity-pools providers describe "$provider" \
      --workload-identity-pool "$pool" \
      --location global \
      --format "value(name)"
  )"
  echo "GitHub WIF provider: $provider_name"
fi

echo "Bootstrap complete."
echo "Add secret versions, create Cloud SQL and Memorystore, then run deploy.sh."
