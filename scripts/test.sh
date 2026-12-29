#!/usr/bin/env bash
# Check the rules on a freshly deployed lab.
set -uo pipefail
cd "$(dirname "$0")"
failed=0
check() { # description, expected status, text that must appear, text that must not, then as.sh arguments
  local what=$1 status=$2 has=$3 hasnt=$4 out; shift 4
  out=$(./as.sh "$@" 2>&1)
  if [ "${out##*$'\n'}" = "$status" ] && [[ "$out" == *"$has"* ]] && { [ -z "$hasnt" ] || [[ "$out" != *"$hasnt"* ]]; }
  then echo "ok    $what"; else echo "FAIL  $what"; echo "$out" | sed 's/^/      /'; failed=1; fi
}
check "no token is refused"                    401 ""         ""       nobody /orders
check "alice sees Acme orders"                 200 anvil      globe    alice  /orders
check "carol sees Globex orders"               200 globe      anvil    carol  /orders
check "bob, a viewer, gets no prices"          200 anvil      price    bob    /orders
check "bob can't create"                       403 ""         ""       bob    /orders -d '{"item":"x"}'
check "dave has no employer: refused"          403 ""         ""       dave   /orders
check "alice can't read a Globex order"        404 "not found" globe   alice  /orders/3
check "alice can't delete a Globex order"      404 "not found" ""      alice  /orders/3 -X DELETE
check "a forged employer header is ignored"    200 anvil      globe    alice  /orders -H 'x-user-id: carol' -H 'x-employer-id: globex'
exit $failed
