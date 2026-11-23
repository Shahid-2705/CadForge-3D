import logging
from typing import Any, Dict, Optional

from app.agents.intent_analyzer import intent_analyzer
from app.schemas import DesignSpecification

logger = logging.getLogger("cadforge.agents.specification")


class SpecificationAgent:
    """Agent 2: Engineering Specification Generator. Produces structured Pydantic JSON."""

    def generate_specification(
        self, prompt: str, answers: Optional[Dict[str, Any]] = None
    ) -> DesignSpecification:
        """Constructs a formal DesignSpecification from analyzed design intent."""
        intent = intent_analyzer.analyze_intent(prompt, answers)

        dims = intent.get("dimensions", {})
        assumptions = intent.get("assumptions", [])

        # Ensure primary bounding dimensions exist with engineering defaults
        if "length" not in dims and "outer_diameter" not in dims and "diameter" not in dims:
            dims["length"] = 80.0
            assumptions.append("Defaulted primary length to 80.0 mm based on mechanical standard.")
        if "width" not in dims:
            dims["width"] = dims.get("length", 80.0) * 0.75
            assumptions.append("Proportioned width to 75% of length.")
        if "height" not in dims:
            dims["height"] = max(10.0, dims.get("width", 60.0) * 0.4)
            assumptions.append("Proportioned height to 40% of width.")

        features = []
        for feat in intent.get("features_detected", []):
            features.append({"type": feat, "enabled": True})

        return DesignSpecification(
            part_name=intent.get("part_name", "Mechanical Component"),
            category=intent.get("category", "mechanical"),
            units="mm",
            dimensions=dims,
            features=features,
            material=intent.get("material", "Aluminium 6061-T6"),
            assumptions=assumptions,
            confidence=0.95,
        )


specification_agent = SpecificationAgent()
