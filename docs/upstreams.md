# Upstream components and integration choices

| Component used | Version or identity | License and source |
| --- | --- | --- |
| Bespoke-MiniCheck, run with the upstream document/claim template through Ollama | 7B, tag `bespoke-minicheck`; exact digest in the live trace | [MiniCheck research code](https://github.com/Liyan06/MiniCheck) uses Apache-2.0. [Bespoke weights](https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B#license) use CC BY-NC 4.0. [Ollama model and input example](https://ollama.com/library/bespoke-minicheck). |
| Anti-Sycophancy runtime skill | 2.0.0, Git blob `000bd564efc953a0409b465ca17b1c5d9e7c20d8` | [Upstream skill](https://github.com/mskadu/opencode-agent-skills/tree/main/skills/anti-sycophancy), MIT. The original text and copyright notice are in vendor/anti-sycophancy. |
| Mem0 OSS Python | mem0ai 2.2.1 | [Tagged source and license](https://github.com/mem0ai/mem0/tree/v2.2.1), Apache-2.0. [Official Mem0–LangGraph example](https://docs.mem0.ai/integrations/langgraph). |
| LangGraph and SQLite checkpoint saver | langgraph 1.2.25, langgraph-checkpoint-sqlite 3.1.3 | [Source and license](https://github.com/langchain-ai/langgraph), MIT. [Checkpoint and thread examples](https://docs.langchain.com/oss/python/langgraph/persistence). |
| Embedded vector store | qdrant-client 1.20.0, local disk | [Qdrant client](https://github.com/qdrant/qdrant-client), Apache-2.0. |
| Local model service and client | Ollama 0.40.19, Python client 0.6.4 | [Ollama](https://github.com/ollama/ollama) and [Python client](https://github.com/ollama/ollama-python), MIT. |
| Model A | qwen2.5:3b | [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE). |
| Model B | llama3.2:3b | [Llama 3.2 Community License](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct/blob/main/LICENSE.txt). |
| Embedding model | nomic-embed-text | [Ollama package](https://ollama.com/library/nomic-embed-text), [Nomic model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5), Apache-2.0. |

## Reused code and skills

The existing entry points, Ollama API, original anti-sycophancy text, MiniCheck yes/no contract, local Mem0 backend and LangGraph graph remain the foundation. The project loads the vendored skill into each agent's system message **before** generation. MiniCheck runs on that generated answer. On a rejected claim the agent can revise using the rejection and current evidence. The checker and its weights come from upstream. The runtime does not use the MiniCheck Python research package.

The [official Mem0 skill](https://github.com/mem0ai/mem0/blob/v2.2.1/skills/mem0/SKILL.md) and its [OSS Python reference](https://github.com/mem0ai/mem0/blob/v2.2.1/skills/mem0/client/python.md) guided the implementation of project filters, top_k and the local Memory interface. These are development references. The original anti-sycophancy skill runs during inference. GitHub MCP was used to inspect and commit repository files, read upstream sources, and inspect Actions history. The Python application calls Mem0 and LangGraph directly.

## Why the connection code exists

Mem0 supplies vector search, embedding, history and updates. The adapter attaches project and source provenance, writes only verified claims with infer=False, and reads back the ID. A source revision lets the receiving agent update the correct record. Records missing provenance from the earlier prototype are excluded from verified reads. LangGraph supplies durable task ordering and SQLite checkpoints. The integration carries instructions, pending work and source references between the graph nodes. The runner independently checks the model responses, memory identity and the resulting draft in a synthetic scenario.

## Distribution and data

The repository contains source code, the MIT prompt and synthetic test evidence. Download model weights separately. Check each weight license for the intended use, especially commercial use. Choosing a license for this project's own code and a full security review are pending before public release. Runtime memory, checkpoint databases and custom-input logs belong outside version control. Caller-supplied documents are assumed authoritative for their scope; citation checks establish consistency with those documents.
