#!/usr/bin/env bash
# Load images exported by export-airgap.sh on the isolated host, then:
#   docker compose up -d && docker compose logs -f
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f airgap/images.tar ] || { echo "airgap/images.tar not found"; exit 1; }
docker load -i airgap/images.tar

if [ -f airgap/ollama-volume.tgz ]; then
  docker volume create private-ai-box_ollama >/dev/null
  docker run --rm -v private-ai-box_ollama:/to -v "$PWD/airgap":/from alpine \
    sh -c 'tar xzf /from/ollama-volume.tgz -C /to'
  echo "Restored Ollama models volume."
fi
echo "Images loaded. Run: docker compose up -d"
