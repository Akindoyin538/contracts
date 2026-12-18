#!/usr/bin/env bash
# Deploy, initialize and verify a single mainnet contract package.
# Usage: mainnet-deploy-contract.sh <package>
# Extracted from mainnet-deploy.yml so each contract runs in its own workflow
# step and its checkpoint is uploaded before the next contract starts.
set -euo pipefail
PKG="${1:?package name required}"
mkdir -p deployed/checkpoints
VAR=$(echo "$PKG" | tr '[:lower:]' '[:upper:]')
CHECKPOINT="deployed/checkpoints/${PKG}.env"
CONTRACT_ID=""
DEPLOY_STATUS=""
if [ -f "$CHECKPOINT" ]; then
  # shellcheck disable=SC1090
  . "$CHECKPOINT"
fi
ID=""
if [ -n "${CONTRACT_ID:-}" ]; then
  # Read back the existing deployment before reuse: the ID must
  # still resolve on-chain, otherwise we fall through to redeploy.
  if stellar contract info interface \
      --id "$CONTRACT_ID" \
      --network "$NETWORK" >/dev/null 2>&1; then
    echo "::notice::Resuming ${PKG}; reusing existing ID ${CONTRACT_ID}"
    echo "${VAR}=${CONTRACT_ID}" >> "$GITHUB_ENV"
    ID="$CONTRACT_ID"
    if [ "${DEPLOY_STATUS:-}" = "initialized" ]; then
      echo "::notice::${PKG} already initialized; skipping init"
    else
      # Deployed but not initialized: resume at the init step only.
      stellar contract invoke \
        --id "$ID" \
        --source-account "$DEPLOYER_SECRET" \
        --network "$NETWORK" \
        -- init --admin "$ADMIN_PUBLIC"
      {
        echo "CONTRACT_ID=${ID}"
        echo "PACKAGE=${PKG}"
        echo "DEPLOY_STATUS=initialized"
        echo "DEPLOYED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
      } > "$CHECKPOINT"
    fi
  else
    echo "::warning::Checkpoint ID ${CONTRACT_ID} for ${PKG} not found on-chain; redeploying"
  fi
fi
if [ -z "$ID" ]; then
  ID=$(stellar contract deploy \
    --wasm "target/wasm32v1-none/release/${PKG}.wasm" \
    --source-account "$DEPLOYER_SECRET" \
    --network "$NETWORK")
  echo "::notice::${PKG}=${ID}"
  {
    echo "CONTRACT_ID=${ID}"
    echo "PACKAGE=${PKG}"
    echo "DEPLOY_STATUS=deployed"
    echo "DEPLOYED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  } > "$CHECKPOINT"
  stellar contract invoke \
    --id "$ID" \
    --source-account "$DEPLOYER_SECRET" \
    --network "$NETWORK" \
    -- init --admin "$ADMIN_PUBLIC"
  {
    echo "CONTRACT_ID=${ID}"
    echo "PACKAGE=${PKG}"
    echo "DEPLOY_STATUS=initialized"
    echo "DEPLOYED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  } > "$CHECKPOINT"
fi
# Post-init readback: verify on-chain admin and stored version match intent.
# This runs for every path (fresh deploy, deployed-only resume, and
# already-initialized resume) before the contract is treated as verified.
EXPECTED_VERSION=$(cargo metadata --no-deps --format-version 1 \
  | jq -r --arg pkg "$(echo "$PKG" | tr '_' '-')" '.packages[] | select(.name == $pkg) | .version')
ACTUAL_ADMIN=$(stellar contract invoke \
  --id "$ID" \
  --source-account "$DEPLOYER_SECRET" \
  --network "$NETWORK" \
  -- admin 2>/dev/null | tr -d '"' | tr -d '[:space:]')
ACTUAL_VERSION=$(stellar contract invoke \
  --id "$ID" \
  --source-account "$DEPLOYER_SECRET" \
  --network "$NETWORK" \
  -- get_version 2>/dev/null | tr -d '"' | tr -d '[:space:]')
if [ "$ACTUAL_ADMIN" != "$ADMIN_PUBLIC" ]; then
  echo "::error::${PKG} admin mismatch: expected '$ADMIN_PUBLIC', got '$ACTUAL_ADMIN'"
  exit 1
fi
if [ "$ACTUAL_VERSION" != "$EXPECTED_VERSION" ]; then
  echo "::error::${PKG} version mismatch: expected '$EXPECTED_VERSION', got '$ACTUAL_VERSION'"
  exit 1
fi
echo "::notice::${PKG} verified (admin + version)"
