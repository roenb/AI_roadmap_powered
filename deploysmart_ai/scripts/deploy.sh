#!/bin/bash
# Production deployment script for AWS EKS using Terraform and Kubectl

set -euo pipefail

# --- 1. Environment and Configuration Check ---
TF_VAR_FILE=${1:-regions/us.tfvars}

if [ ! -f "${TF_VAR_FILE}" ]; then
  echo "ERROR: Terraform variable file ${TF_VAR_FILE} not found. Usage: ./scripts/deploy.sh regions/eu.tfvars"
  exit 1
fi

# Extract region and environment from the tfvars file for shell use
REGION=$(grep '^region' "${TF_VAR_FILE}" | cut -d '=' -f 2 | tr -d '" ')
ENV=$(grep '^environment' "${TF_VAR_FILE}" | cut -d '=' -f 2 | tr -d '" ')

echo "🚀 Starting SmartTasks AI Infrastructure Deployment (Region: ${REGION}, Env: ${ENV})" 

# --- 2. Terraform Infrastructure Provisioning ---
cd terraform

WORKSPACE_NAME="${REGION}"

echo "
--- 2.1 Initializing/Selecting Terraform Workspace ---"
terraform init
if ! terraform workspace select "${WORKSPACE_NAME}"; then
  terraform workspace new "${WORKSPACE_NAME}"
fi

echo "
--- 2.2 Planning Infrastructure Changes ---"
terraform plan -var-file="../${TF_VAR_FILE}"

echo "
--- 2.3 Applying Infrastructure Changes (VPC, EKS, S3, IAM, RDS) ---"
terraform apply -var-file="../${TF_VAR_FILE}" -auto-approve

# Get Outputs
EKS_CLUSTER_NAME=$(terraform output -raw cluster_name)
S3_BUCKET_NAME=$(terraform output -raw s3_bucket_name)
REDIS_ENDPOINT=$(terraform output -raw redis_endpoint)
GATEWAY_IRSA_ROLE_ARN=$(terraform output -raw gateway_irsa_role_arn)

cd ..

# --- 3. Kubernetes/EKS Configuration ---

echo "
--- 3.1 Configuring Kubectl for EKS ---"
aws eks update-kubeconfig --name "${EKS_CLUSTER_NAME}" --region "${REGION}"

# --- 4. Application Deployment (Using Helm) ---

echo "
--- 4.1 Applying K8s Manifests (LLM Workers, KEDA, PredictiveScaler) ---"

# NOTE: Namespaces must be created before deployments
kubectl create namespace llm || true
kubectl create namespace redis || true

# Deploy worker deployment and KEDA scaling object
kubectl apply -f kubernetes/llm-worker-deployment.yaml -n llm
kubectl apply -f kubernetes/keda-scaledobject.yaml -n llm

# Deploy Predictive Scaling CRD and controller instance
kubectl apply -f kubernetes/predictive-scaler-crd.yaml

# --- 5. Final Helm Release (Gateway/Router) ---

echo "
--- 5.1 Installing/Upgrading Gateway Helm Chart ---"

# Assuming a Helm chart exists in ./helm/smarttasks
helm upgrade smarttasks-app ./helm/smarttasks \\
  --install \\
  --namespace smarttasks \\
  --create-namespace \\
  --set environment=${ENV} \\
  --set ingress.domainName=${DOMAIN_NAME} \\
  --set gateway.env.S3_DATA_VAULT_BUCKET=${S3_BUCKET_NAME} \\
  --set gateway.env.REDIS_ENDPOINT=${REDIS_ENDPOINT} \\
  --set gateway.env.STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY} \\
  --set gateway.env.STRIPE_WEBHOOK_SECRET=${STRIPE_WEBHOOK_SECRET} \\
  --set gateway.serviceAccount.annotations.eks\\.amazonaws\\.com/role-arn=${GATEWAY_IRSA_ROLE_ARN}

echo "
--- 6. Final Health Check ---"
kubectl rollout status deployment/gateway -n smarttasks

echo "
✅ Deployment successful. Check Terraform outputs for regional endpoints."
