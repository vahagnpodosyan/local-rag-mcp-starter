#!/usr/bin/env bash
# Export all images needed by the stack into ./airgap/images.tar for a connected -> isolated transfer.
set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p airgap
IMAGES=$(docker compose config --images | sort -u)
echo "Saving images:"
echo "$IMAGES"
docker save $IMAGES -o airgap/images.tar
echo "Done: airgap/images.tar"
echo "Also copy: .env, and the ollama volume (docker run --rm -v private-ai-box_ollama:/from -v \"$PWD/airgap\":/to alpine tar czf /to/ollama-volume.tgz -C /from .)"
