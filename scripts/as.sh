#!/usr/bin/env bash
# Call the orders service as a user:  scripts/as.sh alice /orders [curl options]
set -euo pipefail
cd "$(dirname "$0")/.."
user=$1 path=$2; shift 2
auth=()
[ "$user" = nobody ] || auth=(-H "Authorization: Bearer $(python3 scripts/tokens.py "$user")")
kubectl -n authz-lab exec deploy/client -c client -- \
  curl -s -w '\n%{http_code}\n' ${auth[@]+"${auth[@]}"} "$@" "http://orders:8080$path"
