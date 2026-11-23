export interface ParameterSlider {
  name: string;
  value: number;
  is_integer: boolean;
  min_val: number;
  max_val: number;
  step: number;
  unit?: string;
  description?: string;
}

export interface BoundingBox {
  xlen: number;
  ylen: number;
  zlen: number;
  xmin: number;
  ymin: number;
  zmin: number;
  xmax: number;
  ymax: number;
  zmax: number;
}

export interface CADMetrics {
  bounding_box: BoundingBox;
  volume_cm3: number;
  volume_mm3: number;
  surface_area_mm2: number;
  is_watertight: boolean;
  face_count: number;
  edge_count: number;
  vertex_count?: number;
  solid_count?: number;
  chamfer_distance?: number;
  iou?: number;
}

export interface FeatureItem {
  id: string;
  type: string;
  parameters: Record<string, any>;
  workplane?: string;
  dependencies: string[];
  status: string;
  description?: string;
}

export interface FeaturePlan {
  part_name: string;
  category: string;
  features: FeatureItem[];
  units: string;
}

export interface DesignSpecification {
  part_name: string;
  category: string;
  units: string;
  dimensions: Record<string, number>;
  features: Array<Record<string, any>>;
  material: string;
  assumptions: string[];
  confidence: number;
}

export interface ValidationReport {
  is_valid: boolean;
  b_rep_validity: string;
  solid_count: number;
  face_count: number;
  edge_count: number;
  vertex_count: number;
  volume_mm3: number;
  surface_area_mm2: number;
  bounding_box: BoundingBox;
  checks: Record<string, boolean>;
  step_export_ready: boolean;
  details?: string;
}

export interface HardwareStatus {
  gpu_name: string;
  gpu_available: boolean;
  total_vram_gb: number;
  used_vram_gb: number;
  free_vram_gb: number;
  gpu_utilization_pct: number;
  gpu_temp_c: number;
  cuda_driver_version?: string;
  cuda_runtime_available: boolean;
  inference_backend: string;
  current_model: string;
  quantization: string;
  cpu_name: string;
  cpu_cores: number;
  cpu_threads: number;
  ram_total_gb: number;
  ram_available_gb: number;
  ram_load_pct: number;
}

export interface ModelInfo {
  name: string;
  backend: string;
  is_online: boolean;
  context_length: number;
  quantization?: string;
  requires_paid: boolean;
  is_free: boolean;
  description: string;
}

export interface CompileResult {
  success: boolean;
  code: string;
  parameters: ParameterSlider[];
  metrics: CADMetrics;
  validation?: ValidationReport;
  feature_tree?: FeatureItem[];
  step_url?: string;
  stl_url?: string;
  glb_url?: string;
  glb_base64?: string;
  dxf_3d_url?: string;
  dwg_3d_url?: string;
  dwg_3d_status?: string;
  dxf_2d_url?: string;
  dwg_2d_url?: string;
  dwg_2d_status?: string;
  dwg_url?: string;
  dxf_url?: string;
  dwg_status?: string;
  py_url?: string;
  error_type?: string;
  traceback?: string;
  line_number?: number;
  execution_ms: number;
}

export interface GenerationStep {
  turn: number;
  action: string;
  code: string;
  success: boolean;
  error?: string;
  execution_ms: number;
}

export interface GenerateResult {
  design_id?: string;
  success: boolean;
  prompt: string;
  thought?: string;
  specification?: DesignSpecification;
  feature_plan?: FeaturePlan;
  feature_tree: FeatureItem[];
  code: string;
  parameters: ParameterSlider[];
  metrics: CADMetrics;
  validation?: ValidationReport;
  step_url?: string;
  stl_url?: string;
  glb_url?: string;
  glb_base64?: string;
  dxf_3d_url?: string;
  dwg_3d_url?: string;
  dwg_3d_status?: string;
  dxf_2d_url?: string;
  dwg_2d_url?: string;
  dwg_2d_status?: string;
  dwg_url?: string;
  dxf_url?: string;
  dwg_status?: string;
  py_url?: string;
  attempts: number;
  history: GenerationStep[];
  error_type?: string;
  traceback?: string;
  execution_ms: number;
  inference_backend?: string;
  inference_latency_ms?: number;
  tokens_per_second?: number;
}

export interface ClarifyQuestion {
  id: string;
  question: string;
  default_value: any;
  unit?: string;
  options?: string[];
}

export interface ClarificationResponse {
  needs_clarification: boolean;
  questions: ClarifyQuestion[];
  summary?: string;
}

export interface PresetModel {
  title: string;
  category: string;
  description: string;
  prompt: string;
  code: string;
}

export interface SketchAnalysis {
  detected_object: string;
  explicit_dimensions: Record<string, number>;
  estimated_dimensions: Record<string, number>;
  assumptions: string[];
  confidence: number;
  proposed_spec?: DesignSpecification;
}
