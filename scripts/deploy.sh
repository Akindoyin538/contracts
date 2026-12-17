#!/usr/bin/env bash
#
# scripts/deploy.sh — Testnet deploy entrypoint invoked by .github/workflows/testnet-deploy.yml
#
# Usage:
#   scripts/deploy.sh [--resume] [--checkpoint <file>]
#
# Environment:
#   STELLAR_NETWORK            (default: testnet)   Network passed to the Stellar CLI.
#   STELLAR_SOURCE             (required)           Source identity/secret used for signing.
#   STELLAR_RPC_URL            (optional)           RPC endpoint override.
#   STELLAR_NETWORK_PASSPHRASE (optional)           Network passphrase override.
#   DEPLOY_WASM                (required)           Path to the contract WASM to deploy.
#   DEPLOY_CONTRACT_ID         (optional)           Existing contract id to invoke after deploy.
#   DEPLOY_FN                  (optional)           Contract function to invoke (default: init).
#   DEPLOY_ARGS                (optional)           Space-separated args for the invoke call.
#   STELLAR_BIN                (default: stellar)   Stellar CLI binary (overridable for tests).
#
# The script is intentionally thin: all chain interaction is delegated to the
# `stellar` CLI so it can be exercised with a stub binary in tests.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

RESUME=0
CHECKPOINT_FILE=""

usage() {
  cat <<'EOF'
Usage: scripts/deploy.sh [--resume] [--checkpoint <file>]

Options:
  --resume              Resume a previously interrupted deployment using the checkpoint file.
  --checkpoint <file>   Path to the checkpoint file (default: .deploy-checkpoint).
  -h, --help            Show this help message and exit.
EOF
}

log() {
  printf '[deploy] %s\n' "$*" >&2
}

die() {
  printf '[deploy] ERROR: %s\n' "$*" >&2
  exit 1
}

# --- Argument parsing -------------------------------------------------------
while [[ $# -gt 0 ]]; do
  case "$1" in
    --resume)
      RESUME=1
      shift
      ;;
    --checkpoint)
      [[ $# -ge 2 ]] || die "--checkpoint requires a file argument"
      CHECKPOINT_FILE="$2"
      shift 2
      ;;
    --checkpoint=*)
      CHECKPOINT_FILE="${1#*=}"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die "unknown argument: $1 (use --help for usage)"
      ;;
  esac
done

# --- Configuration ----------------------------------------------------------
STELLAR_BIN="${STELLAR_BIN:-stellar}"
STELLAR_NETWORK="${STELLAR_NETWORK:-testnet}"
DEPLOY_FN="${DEPLOY_FN:-init}"
CHECKPOINT_FILE="${CHECKPOINT_FILE:-${REPO_ROOT}/.deploy-checkpoint}"

# --- Preflight checks -------------------------------------------------------
command -v "${STELLAR_BIN}" >/dev/null 2>&1 \
  || die "Stellar CLI not found: '${STELLAR_BIN}'. Install it or set STELLAR_BIN."

[[ -n "${STELLAR_SOURCE:-}" ]] \
  || die "STELLAR_SOURCE is required (source identity or secret key for signing)."

[[ -n "${DEPLOY_WASM:-}" ]] \
  || die "DEPLOY_WASM is required (path to the contract WASM to deploy)."

if [[ ! -f "${DEPLOY_WASM}" ]]; then
  die "DEPLOY_WASM does not exist: ${DEPLOY_WASM}"
fi

# --- Checkpoint handling ----------------------------------------------------
CONTRACT_ID=""

if [[ -f "${CHECKPOINT_FILE}" ]]; then
  # shellcheck disable=SC1090
  source "${CHECKPOINT_FILE}"
  CONTRACT_ID="${CONTRACT_ID:-}"
fi

if [[ "${RESUME}" -eq 1 ]]; then
  log "Resuming deployment using checkpoint: ${CHECKPOINT_FILE}"
  if [[ -z "${CONTRACT_ID}" ]]; then
    log "No contract id recorded in checkpoint; a fresh deploy will be performed."
  else
    log "Found existing contract id in checkpoint: ${CONTRACT_ID}"
  fi
fi

write_checkpoint() {
  local id="$1"
  {
    printf 'CONTRACT_ID=%q\n' "${id}"
  } > "${CHECKPOINT_FILE}"
  log "Checkpoint written: ${CHECKPOINT_FILE}"
}

# --- Deploy -----------------------------------------------------------------
if [[ -z "${CONTRACT_ID}" ]]; then
  log "Deploying WASM '${DEPLOY_WASM}' to network '${STELLAR_NETWORK}'..."

  deploy_cmd=(
    "${STELLAR_BIN}" contract deploy
    --wasm "${DEPLOY_WASM}"
    --source "${STELLAR_SOURCE}"
    --network "${STELLAR_NETWORK}"
  )

  if [[ -n "${STELLAR_RPC_URL:-}" ]]; then
    deploy_cmd+=(--rpc-url "${STELLAR_RPC_URL}")
  fi

  if [[ -n "${STELLAR_NETWORK_PASSPHRASE:-}" ]]; then
    deploy_cmd+=(--network-passphrase "${STELLAR_NETWORK_PASSPHRASE}")
  fi

  CONTRACT_ID="$("${deploy_cmd[@]}")"
  CONTRACT_ID="$(printf '%s' "${CONTRACT_ID}" | tr -d '[:space:]')"

  [[ -n "${CONTRACT_ID}" ]] || die "stellar contract deploy returned an empty contract id"

  log "Deployed contract id: ${CONTRACT_ID}"
  write_checkpoint "${CONTRACT_ID}"
else
  log "Skipping deploy; using contract id from checkpoint: ${CONTRACT_ID}"
fi

# --- Invoke -----------------------------------------------------------------
if [[ -n "${DEPLOY_CONTRACT_ID:-}" ]]; then
  CONTRACT_ID="${DEPLOY_CONTRACT_ID}"
fi

log "Invoking '${DEPLOY_FN}' on contract '${CONTRACT_ID}'..."

invoke_cmd=(
  "${STELLAR_BIN}" contract invoke
  --id "${CONTRACT_ID}"
  --source "${STELLAR_SOURCE}"
  --network "${STELLAR_NETWORK}"
  -- "${DEPLOY_FN}"
)

if [[ -n "${STELLAR_RPC_URL:-}" ]]; then
  invoke_cmd+=(--rpc-url "${STELLAR_RPC_URL}")
fi

if [[ -n "${STELLAR_NETWORK_PASSPHRASE:-}" ]]; then
  invoke_cmd+=(--network-passphrase "${STELLAR_NETWORK_PASSPHRASE}")
fi

if [[ -n "${DEPLOY_ARGS:-}" ]]; then
  # shellcheck disable=SC2206
  extra_args=( ${DEPLOY_ARGS} )
  invoke_cmd+=( "${extra_args[@]}" )
fi

"${invoke_cmd[@]}"

log "Deployment complete. Contract id: ${CONTRACT_ID}"
printf '%s\n' "${CONTRACT_ID}"
</｜｜DSML｜｜ parameter>
</｜｜DSML｜｜ invoke>
</｜｜DSML｜｜ calls>