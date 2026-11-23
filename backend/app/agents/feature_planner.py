import logging
from typing import Any, Dict, List, Optional
from app.cad_kernel.feature_engine import feature_engine
from app.schemas import DesignSpecification, FeatureItem, FeaturePlan

logger = logging.getLogger("cadforge.agents.planner")


class FeaturePlanner:
    """Agent 4: Parametric Feature Planner. Generates dependency-aware feature trees."""

    def plan_features(self, prompt: str, spec: DesignSpecification) -> FeaturePlan:
        """
        Synthesizes a structured, dependency-aware CAD feature tree
        linking base sketches, extrusions, cuts, holes, and edge blends.
        """
        # Retrieve feature tree synthesized by the universal feature engine
        _, _, feature_plan = feature_engine.synthesize(prompt, spec)
        return feature_plan


feature_planner = FeaturePlanner()
