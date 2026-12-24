#!/bin/zsh
# Qwen 4 without thinking on the code and project tests. Use: overnight/qwen4_off.sh <stop time>.
cd ${0:A:h}/.. || exit 1
[ -n "$1" ] || { echo "give a stop time"; exit 1; }
lsof -nP -iTCP:11434 -sTCP:LISTEN >/dev/null && { echo "a model server is already in use on port 11434"; exit 1; }
OLLAMA_CONTEXT_LENGTH=49152 OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_KEEP_ALIVE=2h ollama serve >logs/ollama-qwen4-off.log 2>&1 &
s=$!; echo $s >logs/ollama.pid; trap 'kill $s 2>/dev/null; wait $s 2>/dev/null; echo "model server stopped"' EXIT INT TERM
for i in {1..30}; do curl -s localhost:11434/api/version >/dev/null && break; sleep 1; done
ollama show qwen4:35b-a3b >/dev/null 2>&1 || { echo "the model is not installed: ollama pull qwen4:35b-a3b"; exit 1; }
caffeinate -i -w $s &
.venv/bin/python overnight/runner.py overnight/qwen4_off_queue.txt "$1"
