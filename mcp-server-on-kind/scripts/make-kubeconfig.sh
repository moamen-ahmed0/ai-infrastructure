#!/usr/bin/env bash
# Makes reader.kubeconfig: a file with a token for the read-only user (mcp-reader).
# It works for 24 hours. After that, run this script again.
set -euo pipefail
cd "$(dirname "$0")/.."
FILE=reader.kubeconfig
CA=$(mktemp)
trap 'rm -f "$CA"' EXIT
umask 077   # only you can read the file

# 1. Read the address of the cluster and its certificate from your own kubeconfig.
#    The certificate proves that we are talking to the right cluster.
SERVER=$(kubectl config view --minify --raw -o jsonpath='{.clusters[0].cluster.server}')
kubectl config view --minify --raw -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' | base64 --decode > "$CA"

# 2. Ask Kubernetes for a token for mcp-reader.
#    The token proves who the user is.
TOKEN=$(kubectl create token mcp-reader -n llm-app --duration=24h)

# 3. Write the address, the certificate and the token into one file.
#    Your own kubeconfig doesn't change.
rm -f "$FILE"
{
  kubectl config --kubeconfig="$FILE" set-cluster kind --server="$SERVER" --certificate-authority="$CA" --embed-certs=true
  kubectl config --kubeconfig="$FILE" set-credentials mcp-reader --token="$TOKEN"
  kubectl config --kubeconfig="$FILE" set-context reader --cluster=kind --user=mcp-reader --namespace=llm-app
  kubectl config --kubeconfig="$FILE" use-context reader
} > /dev/null
echo "saved $FILE"
