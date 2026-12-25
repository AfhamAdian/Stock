#!/usr/bin/env bash
# Run one time after "git clone". Needs: git, uv, internet.
set -euo pipefail
cd "$(dirname "$0")"

# 1. Python environment
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 2. Kronos code (same version as the results)
if [ ! -d external/Kronos ]; then
  git clone https://github.com/shiyu-coder/Kronos.git external/Kronos
  git -C external/Kronos checkout 67b630e67f6a18c9e9be918d9b4337c960db1e9a
fi

# 3. Kronos models (same versions as the results, from Hugging Face)
.venv/bin/python - <<'PY'
from huggingface_hub import snapshot_download

for name, revision in [
    ("Kronos-small", "901c26c1332695a2a8f243eb2f37243a37bea320"),
    ("Kronos-base", "2b554741eca47781b64468546e77fef3e85130e6"),
    ("Kronos-Tokenizer-base", "0e0117387f39004a9016484a186a908917e22426"),
]:
    snapshot_download(f"NeoQuasar/{name}", revision=revision, local_dir=f"models/{name}")
PY

echo "Setup is complete."
