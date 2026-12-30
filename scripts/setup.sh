#!/usr/bin/env bash
# Shared environment setup for the dev container, Cursor/Grok cloud agents, and CI.
# Any failed command exits immediately so install problems are visible.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export PATH="${HOME}/.local/bin:${PATH}"

need_cmd() {
  command -v "$1" >/dev/null 2>&1
}

as_root() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  elif need_cmd sudo; then
    sudo "$@"
  else
    echo "Need root privileges to run: $*" >&2
    exit 1
  fi
}

install_apt_packages() {
  local missing=()
  local pkg
  for pkg in "$@"; do
    if ! dpkg -s "$pkg" >/dev/null 2>&1; then
      missing+=("$pkg")
    fi
  done

  if [ "${#missing[@]}" -eq 0 ]; then
    return 0
  fi

  if ! need_cmd apt-get; then
    echo "Missing packages (${missing[*]}) and apt-get is not available." >&2
    exit 1
  fi

  as_root apt-get update
  as_root apt-get install -y --no-install-recommends "${missing[@]}"
}

install_uv() {
  if need_cmd uv; then
    return 0
  fi

  if ! need_cmd curl; then
    install_apt_packages curl ca-certificates
  fi

  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="${HOME}/.local/bin:${PATH}"

  if ! need_cmd uv; then
    echo "uv installation failed: uv is not on PATH." >&2
    exit 1
  fi
}

persist_github_path() {
  if [ -n "${GITHUB_PATH:-}" ]; then
    echo "${HOME}/.local/bin" >> "${GITHUB_PATH}"
  fi
}

install_system_tools() {
  local packages=()

  if ! need_cmd git; then
    packages+=(git)
  fi
  if ! need_cmd curl; then
    packages+=(curl)
  fi
  if ! need_cmd cloc; then
    packages+=(cloc)
  fi
  if ! need_cmd gh && apt-cache show gh >/dev/null 2>&1; then
    packages+=(gh)
  fi
  if ! need_cmd cc && ! need_cmd gcc; then
    packages+=(build-essential)
  fi

  if [ "${#packages[@]}" -gt 0 ]; then
    install_apt_packages ca-certificates "${packages[@]}"
  fi
}

install_github_cli() {
  if need_cmd gh; then
    return 0
  fi

  if ! need_cmd apt-get; then
    echo "GitHub CLI (gh) is required but apt-get is not available." >&2
    exit 1
  fi

  if ! need_cmd curl; then
    install_apt_packages curl ca-certificates
  fi

  as_root mkdir -p -m 755 /etc/apt/keyrings
  curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
    | as_root tee /etc/apt/keyrings/githubcli-archive-keyring.gpg >/dev/null
  as_root chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
    | as_root tee /etc/apt/sources.list.d/github-cli.list >/dev/null
  as_root apt-get update
  as_root apt-get install -y --no-install-recommends gh

  if ! need_cmd gh; then
    echo "GitHub CLI installation failed: gh is not on PATH." >&2
    exit 1
  fi
}

install_system_tools
install_github_cli
install_uv
persist_github_path

uv python install 3.13
uv sync --locked --python 3.13

echo "Setup complete: $(uv run python --version) with uv $(uv --version)"
