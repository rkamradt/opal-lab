#!/usr/bin/env bash
# Kill only the OPA process inside the sidecar. OPAL should bring it back with its data.
kubectl -n authz-lab exec deploy/orders -c opal-client -- \
  sh -c 'for p in /proc/[0-9]*; do [ "$(cat $p/comm 2>/dev/null)" = opa ] && kill "${p#/proc/}" && echo "killed OPA"; done; true'
