#!/usr/bin/env bash
# Move a user:  scripts/employer.sh carol acme     Remove a user:  scripts/employer.sh carol none
set -euo pipefail
url="http://users.authz-system:8080/users/$1"
if [ "$2" = none ]; then set -- -X DELETE "$url"; else set -- -X PUT -d "{\"employer\":\"$2\"}" "$url"; fi
kubectl -n authz-lab exec deploy/client -c client -- curl -s "$@"; echo
