#!/usr/bin/env bash
# Pack the policy and apply the lab. Run it again after any policy or app change.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f policy/jwks/data.json ] || python3 scripts/tokens.py init
COPYFILE_DISABLE=1 tar --exclude='*_test.rego' --exclude='.DS_Store' -czf bundle.tar.gz -C policy .
kubectl apply -k .
for d in policy-bundle opal-server users; do kubectl -n authz-system rollout status "deploy/$d" --timeout=5m; done
for d in orders client; do kubectl -n authz-lab rollout status "deploy/$d" --timeout=5m; done
echo "Deployed. A policy change reaches OPA within about 15 seconds."
