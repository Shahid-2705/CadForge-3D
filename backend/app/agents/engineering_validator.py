import logging
from typing import List, Tuple
from app.schemas import DesignSpecification

logger = logging.getLogger("cadforge.agents.validator")


class EngineeringValidator:
    """Agent 3: Specification Validator. Enforces geometric feasibility."""

    def validate_specification(self, spec: DesignSpecification) -> Tuple[bool, List[str]]:
        """
        Validates internal consistency, dimensional bounds, and geometric feasibility.
        Returns (is_valid, list_of_warnings_or_errors).
        """
        errors = []
        dims = spec.dimensions

        # 1. Non-zero and positive dimensions
        for dim_name, val in dims.items():
            if val <= 0:
                errors.append(f"Dimension '{dim_name}' must be positive, got {val} mm.")
            elif val > 10000.0:
                errors.append(f"Dimension '{dim_name}'={val} mm exceeds maximum build envelope (10m).")

        # 2. Aspect ratio / thin wall checks
        length = dims.get("length", 100.0)
        width = dims.get("width", 100.0)
        height = dims.get("height", 10.0)
        min_dim = min(length, width, height)

        if "wall_thickness" in dims:
            wt = dims["wall_thickness"]
            if wt <= 0.4:
                errors.append(f"Wall thickness {wt} mm is below structural minimum (0.5 mm).")
            if wt >= min_dim / 2.0:
                errors.append(f"Wall thickness {wt} mm exceeds part envelope ({min_dim / 2.0} mm).")

        # 3. Hole diameter checks
        if "hole_diameter" in dims:
            hd = dims["hole_diameter"]
            if hd >= min_dim:
                errors.append(f"Hole diameter {hd} mm cannot exceed minimum part dimension {min_dim} mm.")

        is_valid = len(errors) == 0
        return is_valid, errors


engineering_validator = EngineeringValidator()
