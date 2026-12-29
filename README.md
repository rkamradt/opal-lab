# OPAL lab: Istio + OPA + OPAL guarding a dummy orders service

```
client -> Envoy (Istio sidecar) -> OPA: may this user call this endpoint?
                 |
                 v
           orders service ------> OPA: which rows? (returned as a SQL condition)

policy tarball (nginx) --> OPAL server --> OPAL client --> OPA   (policy)
users service ---------------- notify ----^      |
      ^------------ fetch the employer map ------+               (live data)
```

The orders container and the `opal-client` container share a pod. OPA runs inside `opal-client`.

Four users: **alice** (buyer, Acme), **bob** (viewer, Acme), **carol** (buyer, Globex), **dave** (buyer, no employer).

## Before you start

- Kubernetes 1.33 to 1.37 for Istio 1.32: `kubectl version`
- An amd64 node. For arm64, change the OPA download URL and checksum in `k8s/30-orders.yaml`.
- No Istio already there: `kubectl get crd | grep istio.io` should print nothing. If it prints
  something, stop: step 1 could overwrite an existing install.
- About 1.5 GB of free memory: `kubectl top nodes`
- `istioctl` 1.32.2, Python 3 and openssl on the machine you run this from
- The cluster can download from GitHub and Docker Hub

## 1. Install Istio

```bash
istioctl x precheck
istioctl install -f istio.yaml
kubectl -n istio-system get pods
```

This adds only the control plane. Sidecars go only into namespaces labelled for them, so nothing
else on the cluster changes. `istio.yaml` also registers OPA as an external authorizer.

## 2. Deploy OPAL, OPA and the apps

```bash
scripts/deploy.sh
kubectl -n authz-lab get pods     # orders should be 3/3
```

## 3. Check the rules

```bash
scripts/test.sh
```

Nine checks should say `ok`. Then look around yourself:

```bash
scripts/as.sh alice  /orders
scripts/as.sh bob    /orders       # same rows, fewer fields
scripts/as.sh carol  /orders/1     # another employer's order: 404
scripts/as.sh nobody /orders       # 401
```

## 4. Experiments

| Try | Expect |
|---|---|
| `scripts/employer.sh carol acme`, then `scripts/as.sh carol /orders` | Carol sees Acme's orders within a second or so. Nothing restarted. |
| `scripts/employer.sh carol none` | Carol gets 403. |
| In `policy/orders.rego`, change the rule to `include if input.orders.created_by == input.user.sub`, then `scripts/deploy.sh` | Alice sees only her own orders. The orders service didn't change. |
| `scripts/kill-opa.sh`, then call as alice straight away | A brief refusal, then normal. OPAL restarted OPA and reloaded it. |
| `kubectl -n authz-system scale deploy/opal-server --replicas=0` | Requests still work, but on frozen data. |
| ...then `scripts/kill-opa.sh` as well | Requests are refused and the pod stays unready until the OPAL server is back. |

Finish the last two with `kubectl -n authz-system scale deploy/opal-server --replicas=1`.

## If something is wrong

```bash
kubectl -n authz-lab logs deploy/orders -c opal-client | grep -E 'ERROR|WARN'   # policy or data didn't load
kubectl -n authz-lab logs deploy/orders -c get-opa                              # OPA download
kubectl -n authz-lab logs deploy/orders -c istio-proxy | tail                   # what Envoy did
istioctl analyze -n authz-lab
kubectl -n authz-lab exec deploy/client -c client -- true                       # client pod is up

# What OPA has loaded (in another terminal: kubectl -n authz-lab port-forward deploy/orders 8181:8181)
curl -s localhost:8181/v1/data/user_employers
```

A 403 for everyone usually means OPA has no policy, or Envoy can't reach it.

Don't test the orders service through `kubectl port-forward`: that goes straight to the app and
skips Envoy, so OPA is never asked.

## Lab shortcuts to replace before real use

- **OPAL authentication is off.** Anyone who can reach the server could push data to every OPA.
- **OPA is downloaded at pod start.** Build an `opal-client` image containing it instead.
- **Tokens come from a script** with a throwaway key. Use your identity provider's keys.
- **One OPAL server.** More than one needs Redis or Postgres behind them.
- **The users service doesn't retry** a failed notification. Only the 5-minute refresh covers it.
- Images such as `nginx:stable-alpine` aren't pinned.

## Clean up

```bash
scripts/cleanup.sh            # the lab
scripts/cleanup.sh --istio    # the lab and Istio
```
