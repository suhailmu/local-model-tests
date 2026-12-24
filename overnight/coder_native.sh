#!/bin/zsh
# Control for Qwen3-Coder-Next: the same file without the Ollama layer (llama-server, Qwen's own chat template, the tool-call parser of llama.cpp).
cd ${0:A:h}/.. || exit 1
lsof -nP -iTCP:11434 -sTCP:LISTEN >/dev/null && { echo "a model server is already in use on port 11434"; exit 1; }
B=$(python3 -c "import json,os; print(next(l['digest'] for l in json.load(open(os.path.expanduser('~/.ollama/models/manifests/registry.ollama.ai/library/qwen3-coder-next/q4_K_M')))['layers'] if l['mediaType'].endswith('image.model')).replace(':','-'))")
$(brew --prefix ollama)/libexec/lib/ollama/llama-server --model ~/.ollama/models/blobs/$B --alias qwen3-coder-next:q4_K_M --host 127.0.0.1 --port 11434 --offline --no-webui -c 49152 -np 1 -b 2048 -ub 2048 --jinja --temp 1.0 --top-k 40 --top-p 0.95 --min-p 0 >logs/llama-server-native.log 2>&1 &
s=$!; trap 'kill $s 2>/dev/null; wait $s 2>/dev/null; echo "model server stopped"' EXIT INT TERM
for i in {1..180}; do curl -sf 127.0.0.1:11434/health >/dev/null && break; sleep 1; done
curl -sf 127.0.0.1:11434/health >/dev/null || { echo "the server did not start"; exit 1; }
caffeinate -i -w $s &
export RES_DIR=$PWD/overnight/results/native; mkdir -p $RES_DIR
ROUTE=openai ONLY=agent langgraph_test/.venv/bin/python langgraph_test/agent_bench.py qwencoder none 10
.venv/bin/python overnight/agentfix.py qwencoder 2 none
.venv/bin/python overnight/agentfix.py qwencoder 2 none hard32
echo "CONTROL DONE"
