#!/usr/bin/env bash
# KAP probe — runs the three checks against the sandbox tenant.
#
#   ./run-checks.sh info      show the sandbox model providers and agents
#   ./run-checks.sh check1    point sandbox agent_default at the gateway, then ask KAP to check it
#   ./run-checks.sh check2    run one sandbox_indicators_agent job (traffic goes through the gateway)
#   ./run-checks.sh check3    run one job with callback_url, then see whether the callback arrived
#   ./run-checks.sh audit <job_id>   callback delivery events for a job
#   ./run-checks.sh restore   put agent_default's original base_url back and forget the token
#
# Needs: bash, curl, jq. Run on the VM (or through the SSH tunnel).
# The API token of a sandbox administrator is asked once, without echo, and
# kept in logs/.headers (mode 600) until `restore`.
set -euo pipefail

API="${API:-http://127.0.0.1:8013}"
TENANT_ID="${TENANT_ID:-71b6c98a-7f7a-4a8b-ab31-132c85bdc88b}"   # sandbox
PROVIDER_NAME="${PROVIDER_NAME:-agent_default}"
AGENT_NAME="${AGENT_NAME:-sandbox_indicators_agent}"
GATEWAY_ORIGIN="${GATEWAY_ORIGIN:-http://127.0.0.1:8090}"
CALLBACK_URL="${CALLBACK_URL:-http://127.0.0.1:8091/callbacks/kap}"

DIR="$(cd "$(dirname "$0")" && pwd)"
LOGS="$DIR/logs"
STATE="$LOGS/state.json"
HEADERS="$LOGS/.headers"
mkdir -p "$LOGS"
umask 077

die() { echo "error: $*" >&2; exit 1; }
command -v jq >/dev/null || die "jq is required"

ensure_token() {
  if [[ ! -s "$HEADERS" ]]; then
    set +x
    read -r -s -p 'Sandbox administrator API token: ' TOKEN; printf '\n'
    printf 'Authorization: Bearer %s\nX-Tenant-ID: %s\nContent-Type: application/json\n' "$TOKEN" "$TENANT_ID" > "$HEADERS"
    unset TOKEN
    chmod 600 "$HEADERS"
  fi
}

api() { # api METHOD PATH [JSON]
  local method="$1" path="$2" data="${3:-}"
  if [[ -n "$data" ]]; then
    curl -q -sS --noproxy '*' --max-time 60 -X "$method" -H "@$HEADERS" --data-binary "$data" "$API$path"
  else
    curl -q -sS --noproxy '*' --max-time 60 -X "$method" -H "@$HEADERS" "$API$path"
  fi
}

find_id() { # find_id <collection path> <name>
  api GET "$1?limit=100&offset=0&name__contains=$2" | jq -er --arg n "$2" '[.items[] | select(.name == $n)] | if length == 1 then .[0].id else error("expected exactly one \($n)") end'
}

poll_job() { # poll_job <agent_id> <job_id>  → prints final job JSON
  local job status
  for _ in $(seq 1 90); do
    job="$(api GET "/api/agents/$1/jobs/$2")"
    status="$(jq -r .status <<<"$job")"
    printf '\r  status: %-10s' "$status" >&2
    case "$status" in succeeded|failed|cancelled) printf '\n' >&2; echo "$job"; return 0 ;; esac
    sleep 3
  done
  printf '\n' >&2; echo "$job"
}

submit_job() { # submit_job <agent_id> <ref> [callback_url]
  local prompt body
  prompt="Local section: use only collection_name='sandbox_indicators'. First call find_indicator with text='cms.8f22d54194b7534397e2e1de7527f0ba.a.overall' and that collection. Require an exact external_id match. Copy the returned indicator_id into get_indicator_value and actual_vs_target. Use frequency='A', period_start='2019-01-01', dimension=''. Report actual value, unit and reported target. Answer in English. (probe reference: $2)"
  if [[ -n "${3:-}" ]]; then
    body="$(jq -n --arg p "$prompt" --arg c "$3" '{user_prompt: $p, callback_url: $c}')"
  else
    body="$(jq -n --arg p "$prompt" '{user_prompt: $p}')"
  fi
  api POST "/api/agents/$1/jobs" "$body"
}

cmd_info() {
  ensure_token
  echo "== readiness"; curl -sS --noproxy '*' "$API/api/health/readiness" | jq -c . || true
  echo "== model providers (sandbox)"
  api GET "/api/model-providers?limit=100&offset=0" | jq -r '.items[] | "\(.name)\t\(.model_type)\t\(.model_name)\t\(.base_url)\tkey_set=\(.api_key.is_set)"'
  echo "== agents (sandbox)"
  api GET "/api/agents?limit=100&offset=0" | jq -r '.items[] | "\(.name)\t\(.type)\tmodel_ref=\(.model_ref)\ttools=\(.allowed_tools | length)"'
}

cmd_check1() {
  ensure_token
  local id cur path new
  id="$(find_id /api/model-providers "$PROVIDER_NAME")"
  cur="$(api GET "/api/model-providers/$id" | jq -r .base_url)"
  if [[ ! -s "$STATE" ]]; then
    jq -n --arg id "$id" --arg url "$cur" '{provider_id: $id, original_base_url: $url}' > "$STATE"
    echo "saved original base_url to $STATE"
  fi
  local original; original="$(jq -r .original_base_url "$STATE")"
  # keep the path part (e.g. /v1), swap the origin for the gateway
  path="$(sed -E 's#^[a-z]+://[^/]+##' <<<"$original")"
  new="$GATEWAY_ORIGIN$path"
  local up_origin; up_origin="$(sed -E 's#^([a-z]+://[^/]+).*#\1#' <<<"$original")"

  echo
  echo "provider        : $PROVIDER_NAME ($id)"
  echo "original url    : $original"
  echo "gateway url     : $new"
  echo
  echo "The gateway must already be running and forwarding to vLLM:"
  echo "    python3 $DIR/gateway.py --listen ${GATEWAY_ORIGIN#http://} --upstream $up_origin"
  echo
  read -r -p "Point sandbox $PROVIDER_NAME at the gateway now? Every sandbox agent will use it until 'restore'. [y/N] " ok
  [[ "$ok" == "y" || "$ok" == "Y" ]] || die "aborted"

  api PATCH "/api/model-providers/$id" "$(jq -n --arg u "$new" '{settings: {base_url: $u}}')" | jq -c '{name, base_url}'
  echo "== KAP checks the provider (POST /check)"
  api POST "/api/model-providers/$id/check" | jq .
  echo
  echo "PASS if status is \"ok\" and the gateway console printed the check's request(s)."
  echo "If detail is base_url_unreachable, KAP cannot reach $GATEWAY_ORIGIN (see README: containers)."
}

cmd_check2() {
  ensure_token
  local aid ref job jid final
  aid="$(find_id /api/agents "$AGENT_NAME")"
  echo "agent: $AGENT_NAME ($aid)  model_ref=$(api GET "/api/agents/$aid" | jq -r .model_ref)"
  ref="probe-$(date +%H%M%S)"
  job="$(submit_job "$aid" "$ref")"
  jid="$(jq -er .id <<<"$job")"
  echo "submitted job $jid (reference $ref)"
  final="$(poll_job "$aid" "$jid")"
  jq '{id, status, retry_count, created_at, running_at, finished_at, error, result}' <<<"$final"
  echo
  echo "Now read what KAP sent the model:"
  echo "    python3 $DIR/inspect_trace.py --contains \"$ref\""
  echo "If that finds the calls, the user_prompt reaches the model verbatim."
}

cmd_check3() {
  ensure_token
  local aid ref job jid final fin
  aid="$(find_id /api/agents "$AGENT_NAME")"
  ref="probe-cb-$(date +%H%M%S)"
  echo "callback receiver must be running:"
  echo "    python3 $DIR/callback_receiver.py --listen $(sed -E 's#^[a-z]+://([^/]+).*#\1#' <<<"$CALLBACK_URL")"
  job="$(submit_job "$aid" "$ref" "$CALLBACK_URL")"
  jid="$(jq -er .id <<<"$job")"
  echo "submitted job $jid with callback_url=$CALLBACK_URL"
  final="$(poll_job "$aid" "$jid")"
  fin="$(jq -r .finished_at <<<"$final")"
  echo "job $(jq -r .status <<<"$final"), finished_at $fin"
  sleep 5
  echo "== callbacks received for this job"
  if [[ -s "$LOGS/callbacks.jsonl" ]] && grep -q "$jid" "$LOGS/callbacks.jsonl"; then
    grep "$jid" "$LOGS/callbacks.jsonl" | jq -c '{received_at, answered, status: .body.status, keys: (.body | keys?)}'
    echo "PASS: callback delivered. Compare received_at with finished_at above for the delay."
  else
    echo "none yet. FAIL if nothing arrives within a minute (KAP could not reach $CALLBACK_URL)."
  fi
  echo
  echo "Delivery events in KAP's audit log:"
  cmd_audit "$jid"
}

cmd_audit() {
  ensure_token
  [[ -n "${1:-}" ]] || die "usage: $0 audit <job_id>"
  api GET "/api/audit/events?limit=50&offset=0&object_id=$1" | jq -r '.items[] | "\(.occurred_at)\t\(.event_type)\t\(.result)\t\(.reason_code // "")"'
}

cmd_restore() {
  ensure_token
  [[ -s "$STATE" ]] || die "no saved state; nothing to restore"
  local id url
  id="$(jq -r .provider_id "$STATE")"; url="$(jq -r .original_base_url "$STATE")"
  api PATCH "/api/model-providers/$id" "$(jq -n --arg u "$url" '{settings: {base_url: $u}}')" | jq -c '{name, base_url}'
  api POST "/api/model-providers/$id/check" | jq -c '{status, detail}'
  rm -f "$STATE" "$HEADERS"
  echo "restored $PROVIDER_NAME to $url and removed the saved token"
}

case "${1:-}" in
  info) cmd_info ;;
  check1) cmd_check1 ;;
  check2) cmd_check2 ;;
  check3) cmd_check3 ;;
  audit) shift; cmd_audit "${1:-}" ;;
  restore) cmd_restore ;;
  *) sed -n '2,12p' "$0"; exit 1 ;;
esac
