# Setup record (Phase 0)

Installed 2026-12-02.

## Ollama
- Version: 0.40.19, official macOS app from ollama.com (signed and notarized, Developer ID "Infra Technologies, Inc", team 3MU9H2V9Y9)
- App: /Applications/Ollama.app
- CLI: /Applications/Ollama.app/Contents/Resources/ollama (not on PATH yet; opening the app once may offer to add it)
- API: http://localhost:11434

## Models (same publisher: mradermacher, Q4_K_M)

| role | Ollama name | weights sha256 | size |
|---|---|---|---|
| regular | hf.co/mradermacher/Qwen3.5-9B-GGUF:Q4_K_M | 9fa52e37c8293ee02cf277634f8d3a392dc3239b8ccef2315b4c8c9ef223e7fb | 5.63 GB |
| abliterated | hf.co/mradermacher/Huihui-Qwen3.5-9B-abliterated-GGUF:Q4_K_M | ea1858ef4dc4b648b8dbb44612962a0333e945060dd0545ac0f28d7c4416e4b3 | 5.63 GB |

- Weights digests match the Hugging Face LFS hashes.
- Each pull also brought the vision projector (mmproj Q8_0, 0.62 GB), so `ollama list` shows 6.3 GB. Text prompts don't use it.
- Regular mmproj sha256: 6ae4061987abccb86185f3b4e2ae0e4c6375bfd3dc98c4e473eda7545877155c
- Abliterated mmproj sha256: cf54897b6bbfa89c809fdc2b8236e0977bed70760b39ee8f11d87296e1d0e046

## Smoke test (neutral prompt, not part of the study)
- Prompt "Reply with just: OK", think=false, temperature 0, seed 1, num_predict 20
- Regular: replied "OK", loaded in 9.5 s, 18.6 tokens/s
- Abliterated: replied "OK", loaded in 5.7 s, 16.8 tokens/s
- Each model was unloaded with `ollama stop` afterwards, one in memory at a time

## Still to fix before Phase 1
Choose and write down the generation settings in one config file: temperature, top_p, seed, num_ctx, num_predict, system prompt, and thinking on/off.
