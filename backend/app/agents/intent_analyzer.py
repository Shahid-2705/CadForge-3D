import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from app.llm.model_router import model_router
from app.schemas import DesignSpecification

logger = logging.getLogger("cadforge.agents.intent")


class IntentAnalyzer:
    """Agent 1: Design Intent Analyzer. Extracts engineering semantics and units."""

    def analyze_intent(self, prompt: str, answers: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Parses user prompt, normalizes units (inches, cm, m -> mm),
        identifies component class, geometry features, explicit vs assumed parameters.
        """
        text = prompt.strip()
        lower = text.lower()

        # 1. Detect Category
        category = "mechanical"
        if any(k in lower for k in ["hydraulic", "fluid", "pipe", "tube", "valve", "nozzle", "microfluidic", "chamber"]):
            category = "fluid_mechanics"
        elif any(k in lower for k in ["enclosure", "pcb", "electronics", "standoff", "pillar"]):
            category = "electronics"
        elif any(k in lower for k in ["extrusion", "heatsink", "heat sink", "fin", "industrial", "fixture"]):
            category = "industrial"
        elif any(k in lower for k in ["bracket", "mount", "gusset", "angle"]):
            category = "structural"

        # 2. Extract dimensions with unit conversion
        # Match e.g. "100 mm", "5 cm", "2 inches", "50 x 40 x 20"
        dimensions: Dict[str, float] = {}
        assumptions: List[str] = []

        # Check for dimensions pattern like 50x40x20 or 50 x 40 x 20
        box_match = re.search(r"(\d+(?:\.\d+)?)\s*[xX*×]\s*(\d+(?:\.\d+)?)(?:\s*[xX*×]\s*(\d+(?:\.\d+)?))?", text)
        if box_match:
            d1 = float(box_match.group(1))
            d2 = float(box_match.group(2))
            d3 = float(box_match.group(3)) if box_match.group(3) else 20.0
            dimensions["length"] = d1
            dimensions["width"] = d2
            dimensions["height"] = d3
        else:
            # Match individual numbers
            nums = [float(n) for n in re.findall(r"[-+]?\d*\.?\d+", text) if float(n) > 0]
            if nums:
                if len(nums) >= 3:
                    dimensions["length"] = nums[0]
                    dimensions["width"] = nums[1]
                    dimensions["height"] = nums[2]
                elif len(nums) == 2:
                    dimensions["length"] = nums[0]
                    dimensions["diameter"] = nums[0]
                    dimensions["height"] = nums[1]
                elif len(nums) == 1:
                    dimensions["primary_dimension"] = nums[0]

        # Handle explicit units
        unit_multipliers = {"inch": 25.4, "in": 25.4, "cm": 10.0, "m": 1000.0, "mm": 1.0}
        for u_str, mult in unit_multipliers.items():
            if re.search(rf"\b\d+\s*{u_str}\b", lower):
                for k, v in list(dimensions.items()):
                    if mult != 1.0:
                        dimensions[k] = round(v * mult, 2)
                        assumptions.append(f"Converted {k} from {u_str} to {dimensions[k]} mm.")
                break

        # Check answers if any
        if answers:
            for k, v in answers.items():
                try:
                    num_val = float(re.findall(r"[-+]?\d*\.?\d+", str(v))[0])
                    dimensions[k] = num_val
                except Exception:
                    pass

        # Detect holes and features
        features_detected = []
        if any(k in lower for k in ["hole", "holes", "bore", "slotted", "slot"]):
            features_detected.append("holes")
        if any(k in lower for k in ["fin", "fins", "rib", "ribs"]):
            features_detected.append("cooling_fins")
        if any(k in lower for k in ["fillet", "fillets", "rounded"]):
            features_detected.append("fillets")
        if any(k in lower for k in ["chamfer", "chamfers", "bevel"]):
            features_detected.append("chamfers")
        if any(k in lower for k in ["pillar", "standoff", "standoffs"]):
            features_detected.append("mounting_pillars")

        # Part name
        words = [w for w in text.split() if len(w) > 2 and w.lower() not in ["create", "design", "make", "with", "the", "and", "for"]]
        part_name = " ".join(words[:4]).title() or "Mechanical Component"

        return {
            "part_name": part_name,
            "category": category,
            "units": "mm",
            "dimensions": dimensions,
            "features_detected": features_detected,
            "assumptions": assumptions,
            "material": "Aluminium" if "alum" in lower else "Steel" if "steel" in lower else "Alloy",
        }


intent_analyzer = IntentAnalyzer()
