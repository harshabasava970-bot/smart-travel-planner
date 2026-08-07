#!/usr/bin/env bash
set -e

# Rust is already installed on Render — just add it to PATH
export PATH="/usr/local/cargo/bin:$HOME/.cargo/bin:$PATH"
export CARGO_HOME="/usr/local/cargo"

echo "==> Rust version: $(rustc --version 2>/dev/null || echo 'not found')"
echo "==> Upgrading pip..."
pip install --upgrade pip setuptools wheel

echo "==> Installing requirements..."
pip install -r requirements.txt

echo "==> Build complete!"
