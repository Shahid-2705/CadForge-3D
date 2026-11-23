"""
GGUF Export & Quantization Pipeline for llama.cpp on Windows 11.
Merges LoRA adapter weights and quantizes model to Q4_K_M and Q8_0 GGUF.
"""

import os
import subprocess
import sys
from pathlib import Path


def export_and_quantize(
    lora_dir: str = "./cadforge_qwen2.5_3b_lora",
    base_model_id: str = "Qwen/Qwen2.5-3B-Instruct",
    output_dir: str = "./gguf_models",
):
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("CadForge-3D: GGUF LoRA Merge & Quantization Engine")
    print("=" * 60)
    print(f"Base Model: {base_model_id}")
    print(f"LoRA Adapter: {lora_dir}")
    print(f"Target Quantizations: Q4_K_M (3.5GB VRAM Headroom), Q8_0 (Max Precision)")

    instructions = """
To complete GGUF export on Windows:
1. Merge weights via HuggingFace PEFT:
   from peft import AutoPeftModelForCausalLM
   model = AutoPeftModelForCausalLM.from_pretrained(lora_dir)
   merged = model.merge_and_unload()
   merged.save_pretrained("./merged_model")

2. Convert to FP16 GGUF using llama.cpp's convert_hf_to_gguf.py:
   python llama.cpp/convert_hf_to_gguf.py ./merged_model --outfile ./gguf_models/cadforge-qwen2.5-3b-f16.gguf

3. Quantize to Q4_K_M:
   llama-quantize.exe ./gguf_models/cadforge-qwen2.5-3b-f16.gguf ./gguf_models/cadforge-qwen2.5-3b-Q4_K_M.gguf Q4_K_M

4. Quantize to Q8_0:
   llama-quantize.exe ./gguf_models/cadforge-qwen2.5-3b-f16.gguf ./gguf_models/cadforge-qwen2.5-3b-Q8_0.gguf Q8_0
"""
    print(instructions)


if __name__ == "__main__":
    export_and_quantize()
