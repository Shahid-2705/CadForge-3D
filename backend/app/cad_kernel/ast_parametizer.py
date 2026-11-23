import ast
import re
from typing import Any, Dict, List, Optional, Tuple, Union
from app.schemas import ParameterSlider


def _infer_unit_and_desc(var_name: str, comment: Optional[str] = None) -> Tuple[str, str]:
    """Infers units (mm, deg, count) and human-friendly description from variable name and comments."""
    clean_name = var_name.replace("_", " ").title()
    if comment:
        comment_clean = comment.strip("# \t")
        if comment_clean.lower() in ["mm", "deg", "degrees", "count", "teeth", "in", "cm"]:
            return comment_clean, clean_name
        return "mm", f"{clean_name} ({comment_clean})"

    lower = var_name.lower()
    if any(k in lower for k in ["angle", "deg", "rotation"]):
        return "deg", clean_name
    elif any(k in lower for k in ["num", "count", "teeth", "segments", "steps"]):
        return "count", clean_name
    elif any(k in lower for k in ["dia", "radius", "len", "width", "height", "thick", "depth", "pitch", "chamfer", "fillet"]):
        return "mm", clean_name
    return "mm", clean_name


def extract_parameters(code: str) -> List[ParameterSlider]:
    """
    Parses a CadQuery script via Python AST and extracts top-level numeric assignments
    suitable for UI parametric sliders.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    lines = code.splitlines()
    line_comments: Dict[int, str] = {}
    for idx, line in enumerate(lines, start=1):
        if "#" in line:
            parts = line.split("#", 1)
            line_comments[idx] = parts[1].strip()

    sliders: List[ParameterSlider] = []

    for stmt in tree.body:
        # Check for top-level assignments like length = 80.0
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if isinstance(target, ast.Name):
                    var_name = target.id
                    val_node = stmt.value
                    sign = 1.0

                    if isinstance(val_node, ast.UnaryOp) and isinstance(val_node.op, ast.USub):
                        sign = -1.0
                        val_node = val_node.operand

                    if isinstance(val_node, ast.Constant) and isinstance(val_node.value, (int, float)):
                        raw_val = val_node.value * sign
                        is_int = isinstance(val_node.value, int) and not isinstance(val_node.value, bool)

                        comment = line_comments.get(stmt.lineno)
                        unit, desc = _infer_unit_and_desc(var_name, comment)

                        if is_int and unit == "count":
                            min_val = float(max(1, int(round(raw_val * 0.2))))
                            max_val = float(max(min_val + 2, int(round(raw_val * 3.0))))
                            step = 1.0
                        elif is_int:
                            min_val = float(max(1, int(round(raw_val * 0.1))))
                            max_val = float(max(min_val + 2, int(round(raw_val * 3.0))))
                            step = 1.0
                        else:
                            abs_val = abs(raw_val)
                            min_val = round(max(0.5, abs_val * 0.1), 2)
                            max_val = round(max(min_val + 1.0, abs_val * 3.0), 2)
                            step = 0.5 if abs_val >= 10 else 0.1

                        sliders.append(
                            ParameterSlider(
                                name=var_name,
                                value=float(raw_val),
                                is_integer=is_int,
                                min_val=min_val,
                                max_val=max_val,
                                step=step,
                                unit=unit,
                                description=desc,
                            )
                        )
        # Stop at the first complex block or workplane creation
        elif isinstance(stmt, (ast.FunctionDef, ast.ClassDef, ast.For, ast.While, ast.If)):
            # Usually parameters are defined in the header preamble
            pass

    return sliders


class ParameterMutator(ast.NodeTransformer):
    """Replaces numeric literals for matching top-level variable names."""

    def __init__(self, overrides: Dict[str, float]):
        super().__init__()
        self.overrides = overrides

    def visit_Assign(self, node: ast.Assign) -> ast.AST:
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in self.overrides:
                new_val = self.overrides[target.id]
                # If target was originally int, cast to int
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, int) and not isinstance(node.value.value, bool):
                    node.value = ast.Constant(value=int(round(new_val)))
                else:
                    node.value = ast.Constant(value=float(new_val))
        return node


def inject_parameters(code: str, overrides: Dict[str, Union[float, int]]) -> str:
    """
    Mutates code with overridden parameter values using AST transformation and unparsing.
    Preserves exact semantics for instant re-compilation (<300ms).
    """
    if not overrides:
        return code

    try:
        tree = ast.parse(code)
        float_overrides = {k: float(v) for k, v in overrides.items()}
        mutator = ParameterMutator(float_overrides)
        mutated_tree = mutator.visit(tree)
        ast.fix_missing_locations(mutated_tree)
        return ast.unparse(mutated_tree)
    except Exception:
        # Fallback to regex replacement for robust safety
        mutated_code = code
        for param, val in overrides.items():
            pattern = rf"^({re.escape(param)}\s*=\s*)[-+]?[0-9]*\.?[0-9]+"
            replacement = rf"\g<1>{val}"
            mutated_code = re.sub(pattern, replacement, mutated_code, flags=re.MULTILINE)
        return mutated_code
