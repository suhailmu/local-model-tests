#!/bin/zsh
# Tests of Qwen3-Coder-Next. Use: overnight/coder.sh <stop time, for example 2026-12-25T06:35>. It does not download the model.
cd ${0:A:h}/.. || exit 1
[ -n "$1" ] || { echo "give a stop time"; exit 1; }
lsof -nP -iTCP:11434 -sTCP:LISTEN >/dev/null && { echo "a model server is already in use on port 11434"; exit 1; }
OLLAMA_CONTEXT_LENGTH=49152 OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_KEEP_ALIVE=2h ollama serve >logs/ollama-coder.log 2>&1 &
s=$!; echo $s >logs/ollama.pid; trap 'kill $s 2>/dev/null; wait $s 2>/dev/null; echo "model server stopped"' EXIT INT TERM
for i in {1..30}; do curl -s localhost:11434/api/version >/dev/null && break; sleep 1; done
ollama show qwen3-coder-next:q4_K_M >/dev/null 2>&1 || { echo "the model is not installed: ollama pull qwen3-coder-next:q4_K_M (52 GB)"; exit 1; }
caffeinate -i -w $s &
.venv/bin/python overnight/runner.py overnight/coder_queue.txt "$1"
