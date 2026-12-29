#!/usr/bin/env bash
# Remove the lab. Add --istio to remove Istio too (only if this lab installed it).
set -uo pipefail
cd "$(dirname "$0")/.."
kubectl delete -k . --ignore-not-found
if [ "${1:-}" = --istio ]; then
  istioctl uninstall --purge -y
  kubectl delete namespace istio-system --ignore-not-found
fi
