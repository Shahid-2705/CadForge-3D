from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class ParameterSlider(BaseModel):
    """AST-extracted dynamic parameter for CAD parametric editing."""
    name: str
    value: float
    is_integer: bool = False
    min_val: float
    max_val: float
    step: float
    unit: Optional[str] = "mm"
    description: Optional[str] = None


class BoundingBox(BaseModel):
    """Bounding box telemetry in millimeters."""
    xlen: float = 0.0
    ylen: float = 0.0
    zlen: float = 0.0
    xmin: float = 0.0
    ymin: float = 0.0
    zmin: float = 0.0
    xmax: float = 0.0
    ymax: float = 0.0
    zmax: float = 0.0


class CADMetrics(BaseModel):
    """Geometric and topological analysis metrics."""
    bounding_box: BoundingBox = Field(default_factory=BoundingBox)
    volume_cm3: float = 0.0
    volume_mm3: float = 0.0
    surface_area_mm2: float = 0.0
    is_watertight: bool = False
    face_count: int = 0
    edge_count: int = 0
    vertex_count: int = 0
    solid_count: int = 1
    chamfer_distance: Optional[float] = None
    iou: Optional[float] = None


class FeatureItem(BaseModel):
    """Parametric feature node in the CAD feature tree."""
    id: str
    type: str  # sketch, extrude, revolve, sweep, loft, hole, fillet, chamfer, pattern, shell, cut, union
    parameters: Dict[str, Any] = Field(default_factory=dict)
    workplane: Optional[str] = "XY"
    dependencies: List[str] = Field(default_factory=list)
    status: str = "valid"  # valid, suppressed, failed
    description: Optional[str] = None


class FeaturePlan(BaseModel):
    """Structured dependency-aware CAD feature plan."""
    part_name: str
    category: str
    features: List[FeatureItem] = Field(default_factory=list)
    units: str = "mm"


class DesignSpecification(BaseModel):
    """Formal mechanical design specification generated from intent."""
    part_name: str
    category: str = "mechanical"
    units: str = "mm"
    dimensions: Dict[str, float] = Field(default_factory=dict)
    features: List[Dict[str, Any]] = Field(default_factory=list)
    material: str = "Aluminium"
    assumptions: List[str] = Field(default_factory=list)
    confidence: float = 0.95


class ValidationReport(BaseModel):
    """Real OpenCASCADE B-Rep geometry validation outcome."""
    is_valid: bool = False
    b_rep_validity: str = "PENDING"  # PASSED, FAILED, WARNING
    solid_count: int = 0
    face_count: int = 0
    edge_count: int = 0
    vertex_count: int = 0
    volume_mm3: float = 0.0
    surface_area_mm2: float = 0.0
    bounding_box: BoundingBox = Field(default_factory=BoundingBox)
    checks: Dict[str, bool] = Field(default_factory=dict)
    step_export_ready: bool = False
    details: Optional[str] = None


class HardwareStatus(BaseModel):
    """Telemetry report for NVIDIA RTX 5060 and Intel i7-14650HX."""
    gpu_name: str = "NVIDIA GeForce RTX 5060 Laptop GPU"
    gpu_available: bool = True
    total_vram_gb: float = 8.0
    used_vram_gb: float = 0.0
    free_vram_gb: float = 8.0
    gpu_utilization_pct: float = 0.0
    gpu_temp_c: float = 0.0
    cuda_driver_version: Optional[str] = None
    cuda_runtime_available: bool = True
    inference_backend: str = "local"
    current_model: str = "qwen2.5-coder:7b"
    quantization: str = "Q4_K_M"
    cpu_name: str = "Intel Core i7-14650HX (16 Cores, 24 Threads)"
    cpu_cores: int = 16
    cpu_threads: int = 24
    ram_total_gb: float = 16.0
    ram_available_gb: float = 8.0
    ram_load_pct: float = 50.0


class ModelInfo(BaseModel):
    """Model discovery metadata with free-only enforcement."""
    name: str
    backend: str  # ollama, llama_cpp, huggingface, transformers
    is_online: bool
    context_length: int = 4096
    quantization: Optional[str] = "4-bit"
    requires_paid: bool = False
    is_free: bool = True
    description: str


class CompileRequest(BaseModel):
    """Request to compile code or apply parametric slider overrides."""
    code: str
    overrides: Optional[Dict[str, float]] = None


class CompileResult(BaseModel):
    """Result of CadQuery kernel compilation."""
    success: bool
    code: str
    parameters: List[ParameterSlider] = Field(default_factory=list)
    metrics: CADMetrics = Field(default_factory=CADMetrics)
    validation: Optional[ValidationReport] = None
    feature_tree: List[FeatureItem] = Field(default_factory=list)
    step_url: Optional[str] = None
    stl_url: Optional[str] = None
    glb_url: Optional[str] = None
    glb_base64: Optional[str] = None
    dxf_3d_url: Optional[str] = None
    dwg_3d_url: Optional[str] = None
    dwg_3d_status: Optional[str] = None
    dxf_2d_url: Optional[str] = None
    dwg_2d_url: Optional[str] = None
    dwg_2d_status: Optional[str] = None
    dwg_url: Optional[str] = None
    dxf_url: Optional[str] = None
    dwg_status: Optional[str] = None
    py_url: Optional[str] = None
    error_type: Optional[str] = None
    traceback: Optional[str] = None
    line_number: Optional[int] = None
    execution_ms: float = 0.0


class ClarifyQuestion(BaseModel):
    """Proactive clarification question for underspecified requests."""
    id: str
    question: str
    default_value: Any
    unit: Optional[str] = None
    options: Optional[List[str]] = None


class ClarificationResponse(BaseModel):
    """Result of specification check."""
    needs_clarification: bool
    questions: List[ClarifyQuestion] = Field(default_factory=list)
    summary: Optional[str] = None


class GenerateRequest(BaseModel):
    """Text-to-CAD generation request."""
    prompt: str
    reference_image: Optional[str] = None
    auto_fill_defaults: bool = True
    clarification_answers: Optional[Dict[str, Any]] = None
    preferred_backend: Optional[str] = None  # ollama, llama_cpp, huggingface
    preferred_model: Optional[str] = None


class RepairRequest(BaseModel):
    """Request to repair a failed CadQuery script."""
    original_prompt: str
    failed_code: str
    error_traceback: str
    error_type: Optional[str] = None
    line_number: Optional[int] = None


class GenerationStep(BaseModel):
    """Telemetry diagnostic record for generation and repair turns."""
    turn: int
    action: str
    code: str
    success: bool
    error: Optional[str] = None
    execution_ms: float = 0.0


class SketchAnalysis(BaseModel):
    """Outcome of engineering sketch or drawing OCR/vision analysis."""
    detected_object: str
    explicit_dimensions: Dict[str, float] = Field(default_factory=dict)
    estimated_dimensions: Dict[str, float] = Field(default_factory=dict)
    assumptions: List[str] = Field(default_factory=list)
    confidence: float = 0.85
    proposed_spec: Optional[DesignSpecification] = None


class ParameterUpdateRequest(BaseModel):
    """Request to modify parametric values live."""
    code: str
    parameter_name: str
    new_value: float


class GenerateResult(BaseModel):
    """End-to-end Text-to-CAD generation outcome."""
    design_id: Optional[str] = None
    success: bool
    prompt: str
    thought: Optional[str] = None
    specification: Optional[DesignSpecification] = None
    feature_plan: Optional[FeaturePlan] = None
    feature_tree: List[FeatureItem] = Field(default_factory=list)
    code: str
    parameters: List[ParameterSlider] = Field(default_factory=list)
    metrics: CADMetrics = Field(default_factory=CADMetrics)
    validation: Optional[ValidationReport] = None
    step_url: Optional[str] = None
    stl_url: Optional[str] = None
    glb_url: Optional[str] = None
    glb_base64: Optional[str] = None
    dxf_3d_url: Optional[str] = None
    dwg_3d_url: Optional[str] = None
    dwg_3d_status: Optional[str] = None
    dxf_2d_url: Optional[str] = None
    dwg_2d_url: Optional[str] = None
    dwg_2d_status: Optional[str] = None
    dwg_url: Optional[str] = None
    dxf_url: Optional[str] = None
    dwg_status: Optional[str] = None
    py_url: Optional[str] = None
    attempts: int = 1
    history: List[GenerationStep] = Field(default_factory=list)
    error_type: Optional[str] = None
    traceback: Optional[str] = None
    execution_ms: float = 0.0
    inference_backend: Optional[str] = None
    inference_latency_ms: Optional[float] = None
    tokens_per_second: Optional[float] = None
