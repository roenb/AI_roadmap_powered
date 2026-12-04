"""Build a TINY random Qwen2-architecture model + tokenizer and export it to ONNX (decoder with past).

Purpose: exercise the ranker plumbing (tokenizer, ONNX session, label scoring, determinism, the
evaluation gate, the browser worker) without downloading real weights. Its rankings are noise by
design - the evaluation gate must keep it OFF. Real weights: see fetch_ranker_model.py.

Needs a separate ML venv: torch, transformers, optimum[onnx], tokenizers.
Usage: python build_test_ranker_model.py <out_dir>
"""
import json
import sys
from pathlib import Path

import torch
from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers
from transformers import PreTrainedTokenizerFast, Qwen2Config, Qwen2ForCausalLM

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "tiny-qwen2-ranker").resolve()
HERE = Path(__file__).resolve().parents[1]
SPECIAL = ["<|endoftext|>", "<|im_start|>", "<|im_end|>"]


def corpus():
    cat = json.loads((HERE / "suite" / "catalog.json").read_text(encoding="utf-8"))
    lines = [t["name"] for t in cat["tools"]] + list(cat["groups"].values())
    lines += ["Rank software for a company profile. Answer with one letter.", "Company size: micro small medium large enterprise",
              "Industry: Region: AI role: Data residency: Category: Options: Which option is this company most likely to use?",
              "system user assistant"] + [f"{chr(65 + i)}. " for i in range(26)]
    return lines * 3


def main():
    torch.manual_seed(0)
    tok = Tokenizer(models.BPE(unk_token=None))
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    tok.train_from_iterator(corpus(), trainers.BpeTrainer(vocab_size=1024, special_tokens=SPECIAL,
                                                          initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
    hf_tok = PreTrainedTokenizerFast(tokenizer_object=tok, eos_token="<|im_end|>", pad_token="<|endoftext|>",
                                     bos_token=None, unk_token=None)
    hf_tok.chat_template = ("{% for m in messages %}<|im_start|>{{ m['role'] }}\n{{ m['content'] }}<|im_end|>\n{% endfor %}"
                            "{% if add_generation_prompt %}<|im_start|>assistant\n{% endif %}")
    cfg = Qwen2Config(vocab_size=len(hf_tok), hidden_size=64, intermediate_size=128, num_hidden_layers=2,
                      num_attention_heads=4, num_key_value_heads=2, max_position_embeddings=1024,
                      eos_token_id=hf_tok.convert_tokens_to_ids("<|im_end|>"),
                      pad_token_id=hf_tok.convert_tokens_to_ids("<|endoftext|>"), tie_word_embeddings=True)
    model = Qwen2ForCausalLM(cfg).eval()
    src = OUT.parent / (OUT.name + "-pt")
    model.save_pretrained(src)
    hf_tok.save_pretrained(src)
    # One forward pass is all the ranker needs, so export the plain decoder (no KV cache) with the
    # TorchScript exporter: inputs input_ids, attention_mask, position_ids -> logits.
    class Wrap(torch.nn.Module):
        def __init__(self, m):
            super().__init__()
            self.m = m

        def forward(self, input_ids, attention_mask, position_ids):
            return self.m(input_ids=input_ids, attention_mask=attention_mask, position_ids=position_ids,
                          use_cache=False).logits

    (OUT / "onnx").mkdir(parents=True, exist_ok=True)
    ids = torch.ones(1, 12, dtype=torch.long)
    torch.onnx.export(Wrap(model), (ids, torch.ones_like(ids), torch.arange(12).unsqueeze(0)), str(OUT / "onnx" / "model.onnx"),
                      input_names=["input_ids", "attention_mask", "position_ids"], output_names=["logits"],
                      dynamic_axes={"input_ids": {0: "batch_size", 1: "sequence_length"},
                                    "attention_mask": {0: "batch_size", 1: "sequence_length"},
                                    "position_ids": {0: "batch_size", 1: "sequence_length"},
                                    "logits": {0: "batch_size", 1: "sequence_length"}},
                      opset_version=17, dynamo=False)
    cfg.use_cache = False
    cfg.save_pretrained(OUT)
    hf_tok.save_pretrained(OUT)
    (OUT / "generation_config.json").write_text(json.dumps({"eos_token_id": cfg.eos_token_id}), encoding="utf-8")
    print("built", OUT)


if __name__ == "__main__":
    main()
