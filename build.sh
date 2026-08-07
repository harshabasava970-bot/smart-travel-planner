#!/usr/bin/env bash
set -e

echo "==> Installing Rust toolchain..."
curl https://sh.rustup.rs -sSf | sh -s -- -y --default-toolchain stable
source "$HOME/.cargo/env"
export PATH="$HOME/.cargo/bin:$PATH"

echo "==> Upgrading pip..."
pip install --upgrade pip setuptools wheel

echo "==> Installing requirements..."
pip install -r requirements.txt

echo "==> Build complete!"
