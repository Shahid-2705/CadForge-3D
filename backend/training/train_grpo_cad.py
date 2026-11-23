"""
GRPO (Generative Policy Optimization) CadQuery Geometric Alignment Trainer.
Reinforces model with AST parsing reward, OpenCASCADE solid validity reward,
and surface point-cloud Chamfer Distance similarity reward.
"""

import ast
import math
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Add backend to sys.path
backend_path = Path(__file__).resolve().parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.cad_kernel.metrics import compute_chamfer_and_iou
from app.cad_kernel.sandbox_runner import execute_cad_script


def extract_code_block(text: str) -> Optional[str]:
    """Extracts python code from <code>...</code> or markdown blocks."""
    if "<code>" in text and "</code>" in text:
        return text.split("<code>", 1)[1].split("</code>", 1)[0].strip()
    if "```python" in text and "```" in text:
        return text.split("```python", 1)[1].split("```", 1)[0].strip()
    return None


def cadquery_grpo_reward_function(
    completions: List[str],
    reference_mesh_paths: Optional[List[Optional[str]]] = None,
    **kwargs,
) -> List[float]:
    """
    Computes GRPO geometric multi-objective reward:
    - +1.0 for valid formatting (<think> + <code>) and AST parseable Python
    - +2.0 for valid, watertight, non-zero volume OpenCASCADE solid compilation
    - +3.0 * exp(-10.0 * chamfer_distance) for geometric fidelity to target mesh
    """
    rewards = []

    for i, completion in enumerate(completions):
        r = 0.0
        code = extract_code_block(completion)

        if not code:
            rewards.append(0.0)
            continue

        # 1. AST syntax parsing reward (+1.0)
        try:
            ast.parse(code)
            r += 1.0
        except SyntaxError:
            rewards.append(0.0)
            continue

        # 2. Kernel execution and watertight validity reward (+2.0)
        compile_res = execute_cad_script(code, timeout=10)
        if compile_res.success and compile_res.metrics.is_watertight and compile_res.metrics.volume_mm3 > 1e-4:
            r += 2.0

            # 3. Geometric Chamfer Distance reward (+3.0 max)
            ref_path = reference_mesh_paths[i] if reference_mesh_paths and i < len(reference_mesh_paths) else None
            if ref_path and Path(ref_path).exists() and compile_res.stl_url:
                try:
                    cd, _ = compute_chamfer_and_iou(compile_res.stl_url, ref_path, num_samples=1024)
                    chamfer_reward = 3.0 * math.exp(-10.0 * cd)
                    r += chamfer_reward
                except Exception:
                    pass
        else:
            # Penalty for kernel syntax or topological failure
            r -= 0.5

        rewards.append(round(r, 4))

    return rewards


def run_grpo_demo():
    print("=" * 60)
    print("CadForge-3D: GRPO Geometric Execution & Chamfer Reward Engine")
    print("=" * 60)

    sample_output = """<think>
Decomposing into XY plane box with center cylinder cut.
</think>
<code>
import cadquery as cq
width = 40.0
length = 40.0
height = 10.0
hole_d = 12.0

result = cq.Workplane("XY").box(length, width, height).faces(">Z").workplane().circle(hole_d / 2.0).cutThruAll()
</code>"""

    print("Evaluating sample generation through GRPO reward function:")
    rewards = cadquery_grpo_reward_function([sample_output])
    print(f"Calculated Reward: {rewards[0]} / 3.0 (Watertight Solid + AST Parse)")


if __name__ == "__main__":
    run_grpo_demo()
