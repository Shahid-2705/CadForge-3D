import axios from 'axios';
import {
  ClarificationResponse,
  CompileResult,
  GenerateResult,
  HardwareStatus,
  ModelInfo,
  PresetModel,
  SketchAnalysis,
} from '../types/cad';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000,
});

export const cadApi = {
  async health(): Promise<any> {
    const res = await api.get('/health');
    return res.data;
  },

  async getHardware(): Promise<HardwareStatus> {
    const res = await api.get<HardwareStatus>('/hardware');
    return res.data;
  },

  async getModels(): Promise<ModelInfo[]> {
    const res = await api.get<ModelInfo[]>('/models');
    return res.data;
  },

  async compile(code: string, overrides?: Record<string, number>): Promise<CompileResult> {
    const res = await api.post<CompileResult>('/compile', {
      code,
      overrides,
    }, { params: { include_glb_base64: false }, timeout: 90000 });
    return res.data;
  },

  async generate(
    prompt: string,
    autoFillDefaults: boolean = true,
    clarificationAnswers?: Record<string, any>,
    referenceImage?: string,
    preferredBackend?: string,
    preferredModel?: string
  ): Promise<GenerateResult> {
    const res = await api.post<GenerateResult>('/generate', {
      prompt,
      auto_fill_defaults: autoFillDefaults,
      clarification_answers: clarificationAnswers,
      reference_image: referenceImage,
      preferred_backend: preferredBackend,
      preferred_model: preferredModel,
    }, { params: { include_glb_base64: false }, timeout: 0 });
    return res.data;
  },

  async clarify(prompt: string): Promise<ClarificationResponse> {
    const res = await api.post<ClarificationResponse>('/clarify', {
      prompt,
    });
    return res.data;
  },

  async getPresets(): Promise<Record<string, PresetModel>> {
    const res = await api.get<Record<string, PresetModel>>('/presets');
    return res.data;
  },

  async updateParameter(code: string, paramName: string, val: number): Promise<CompileResult> {
    const res = await api.post<CompileResult>('/parameters/update', {
      code,
      parameter_name: paramName,
      new_value: val,
    });
    return res.data;
  },

  async uploadSketch(file: File): Promise<SketchAnalysis> {
    const formData = new FormData();
    formData.append('file', file);
    const res = await api.post<SketchAnalysis>('/uploads/sketch', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return res.data;
  },

  getDownloadUrl(filePath: string): string {
    return `/api/download?path=${encodeURIComponent(filePath)}`;
  },
};
