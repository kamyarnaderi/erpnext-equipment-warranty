#!/usr/bin/env bash
# Run only against new containers. No host ports, named volumes or site credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
net="equipment_warranty-$(date +%s)-$$"
db="$net-db"
cache="$net-cache"
runner="$net-runner"
cleanup() {
  docker rm -fv "$runner" "$cache" "$db" >/dev/null 2>&1 || true
  docker network rm "$net" >/dev/null || true
}
docker network create "$net" >/dev/null
trap cleanup EXIT
password=$(openssl rand -hex 20)
docker run -d --name "$db" --network "$net" --network-alias db \
  -e MARIADB_ROOT_PASSWORD="$password" mariadb:11.8 \
  --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci \
  --skip-character-set-client-handshake --innodb-snapshot-isolation=OFF >/dev/null
docker run -d --name "$cache" --network "$net" --network-alias cache redis:7-alpine >/dev/null
docker pull frappe/erpnext:v16.64.1
for _ in {1..60}; do
  if docker exec "$db" healthcheck.sh --connect --innodb_initialized; then break; fi
  sleep 2
done
docker exec "$db" healthcheck.sh --connect --innodb_initialized
docker run -d --name "$runner" --network "$net" --env SITE_PASS="$password" \
  -v "$PWD/equipment_warranty:/opt/synthetic/equipment_warranty:ro" \
  -v "$PWD/integration/site_test.py:/opt/synthetic/site_test.py:ro" \
  -v "$PWD/integration/regression.py:/opt/synthetic/regression.py:ro" \
  --entrypoint sleep frappe/erpnext:v16.64.1 1200 >/dev/null
docker exec "$runner" bash -ec '
    cd /home/frappe/frappe-bench
    export PYTHONPATH="/opt/synthetic:${PYTHONPATH:-}"
    ls -1 apps > sites/apps.txt
    bench set-config -g db_host db
    bench set-config -g redis_cache redis://cache:6379/0
    bench set-config -g redis_queue redis://cache:6379/1
    bench set-config -g redis_socketio redis://cache:6379/2
    bench new-site synthetic.localhost --db-root-password "$SITE_PASS" \
      --admin-password "$SITE_PASS" --mariadb-user-host-login-scope="%"
    bench --site synthetic.localhost install-app erpnext
    cd sites
    ../env/bin/python /opt/synthetic/site_test.py
  '

# Optional reproduction of a pinned upstream change, only in the temporary runner.
if [[ "${1:-}" == "--check-upstream" ]]; then
  work=$(mktemp -d)
  trap 'rm -rf "$work"; cleanup' EXIT
  app=erpnext
  target=erpnext/support/doctype/warranty_claim/warranty_claim.py
  revision=9801e28b015b44be76083820d21f55007134ee4a
  file="/home/frappe/frappe-bench/apps/$app/$target"
  probe() {
    docker exec -w /home/frappe/frappe-bench/sites "$runner" \
      ../env/bin/python /opt/synthetic/regression.py "$1"
  }
  probe before
  git init -q "$work/source"
  git -C "$work/source" fetch -q --no-tags --filter=blob:none --depth=2 \
    "https://github.com/kamyarnaderi/$app.git" "$revision"
  git -C "$work/source" diff "$revision^" "$revision" -- "$target" > "$work/fix.diff"
  mkdir -p "$work/tree/$(dirname "$target")"
  docker cp "$runner:$file" "$work/tree/$target"
  (cd "$work/tree" && git apply ../fix.diff)
  docker cp "$work/tree/$target" "$runner:$file"
  probe after
fi
