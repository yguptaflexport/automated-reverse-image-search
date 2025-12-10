#!/usr/bin/env bash
#
# install-cycode.sh
# Sets up everything needed for Cycode pre‑commit scanning
#
set -e

echo "🔍  Setting up Cycode secret scanning..."

# Install pre‑commit if missing
if ! command -v pre-commit >/dev/null 2>&1; then
  echo "→ Installing pre‑commit..."
  if command -v brew >/dev/null 2>&1; then
      brew install pre-commit
  elif command -v pip >/dev/null 2>&1; then
      pip install pre-commit
  else
      echo "❌  Could not find Homebrew or pip; please install pre‑commit manually."
      exit 1
  fi
else
  echo "✅ pre‑commit already installed"
fi

# Install cycode CLI if missing
if ! command -v cycode >/dev/null 2>&1; then
  echo "→ Installing Cycode CLI..."
  if command -v brew >/dev/null 2>&1; then
      brew install cycode
  elif command -v pip >/dev/null 2>&1; then
      pip install cycode
  else
      echo "❌  Could not find Homebrew or pip; please install cycode manually."
      exit 1
  fi
else
  echo "✅ Cycode CLI already installed"
fi

# --- Cycode authentication ---
echo "→ Checking Cycode authentication..."
if [ "$(cycode -o json status 2>/dev/null | jq -r '.is_authenticated')" != "true" ]; then
  echo "→ No Cycode credentials found."
  echo "   Launching Cycode authentication flow... (you will be prompted to login)"
  cycode auth
else
  echo "✅ Cycode already authenticated"
fi

# Install hooks
echo "→ Installing pre‑commit hooks..."
pre-commit install --hook-type pre-commit
pre-commit install --hook-type pre-push

echo "✅ Cycode pre‑commit hooks installed."
echo "   You can verify by running: pre-commit run --all-files"