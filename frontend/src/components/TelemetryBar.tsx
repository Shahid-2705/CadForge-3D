import React from 'react';
import {
  Download,
  CheckCircle,
  AlertTriangle,
  RotateCw,
  Box,
  Cpu,
  Clock,
  Layers,
  FileDown,
  HardDrive,
  Activity,
  Zap,
  FileText,
} from 'lucide-react';
import { CADMetrics, HardwareStatus, ValidationReport } from '../types/cad';
import { cadApi } from '../api/cadApi';

interface TelemetryBarProps {
  isValid: boolean;
  isCompiling: boolean;
  attempts: number;
  executionMs: number;
  metrics: CADMetrics;
  validation?: ValidationReport;
  hardware?: HardwareStatus;
  inferenceBackend?: string;
  tokensPerSec?: number;
  stepUrl?: string;
  stlUrl?: string;
  glbUrl?: string;
  dxf3dUrl?: string;
  dwg3dUrl?: string;
  dwg3dStatus?: string;
  dxf2dUrl?: string;
  dwg2dUrl?: string;
  dwg2dStatus?: string;
  dwgUrl?: string;
  dxfUrl?: string;
  pyUrl?: string;
  code: string;
}

export const TelemetryBar: React.FC<TelemetryBarProps> = ({
  isValid,
  isCompiling,
  attempts,
  executionMs,
  metrics,
  validation,
  hardware,
  inferenceBackend,
  tokensPerSec,
  stepUrl,
  stlUrl,
  glbUrl,
  dxf3dUrl,
  dwg3dUrl,
  dwg3dStatus,
  dxf2dUrl,
  dwg2dUrl,
  dwg2dStatus,
  dwgUrl,
  dxfUrl,
  pyUrl,
  code,
}) => {
  const bbox = metrics.bounding_box || { xlen: 0, ylen: 0, zlen: 0 };

  const handleDownloadPy = () => {
    if (pyUrl) {
      handleDownload(pyUrl, 'model.py');
    } else {
      const blob = new Blob([code], { type: 'text/x-python' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'model.py';
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  const handleDownload = (filePath?: string, fallbackName?: string) => {
    if (!filePath) return;
    const downloadUrl = cadApi.getDownloadUrl(filePath);
    const a = document.createElement('a');
    a.href = downloadUrl;
    a.download = fallbackName || 'model';
    a.click();
  };

  // Resolved paths for 3D vs 2D
  const active3dDxf = dxf3dUrl || dxfUrl;
  const active3dDwg = dwg3dUrl || dwgUrl;
  const active2dDxf = dxf2dUrl;
  const active2dDwg = dwg2dUrl;

  return (
    <div className="h-13 bg-white border-t border-[#DFE5EF] px-4 flex items-center justify-between text-xs font-mono text-[#263750] select-none shadow-subtle z-20">
      {/* Left: Kernel Status Badge, Latency & Real GPU Telemetry */}
      <div className="flex items-center gap-3">
        {/* Status Badge */}
        {isCompiling ? (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-blue-50 text-[#356AE6] border border-[#356AE6]/30">
            <RotateCw className="w-3.5 h-3.5 animate-spin" />
            <span className="font-semibold text-[11px]">Compiling</span>
          </div>
        ) : isValid ? (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200">
            <CheckCircle className="w-3.5 h-3.5 text-emerald-600" />
            <span className="font-semibold text-[11px]">Valid OpenCASCADE B-Rep</span>
          </div>
        ) : (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-red-50 text-red-700 border border-red-200">
            <AlertTriangle className="w-3.5 h-3.5 text-red-600" />
            <span className="font-semibold text-[11px]">Kernel Error</span>
          </div>
        )}

        {/* Latency & Attempt Counter */}
        <div className="hidden sm:flex items-center gap-2 text-[#718096] text-[11px]">
          <span className="flex items-center gap-1">
            <Clock className="w-3 h-3 text-[#356AE6]" />
            <span className="font-semibold text-[#163A75]">{executionMs} ms</span>
          </span>
          {attempts > 1 && (
            <span className="text-[#E9A65A] font-semibold">
              ({attempts} passes)
            </span>
          )}
        </div>

        {/* Live GPU Telemetry */}
        {hardware && (
          <div className="hidden lg:flex items-center gap-2 px-2.5 py-0.5 rounded-lg bg-[#F7F8FC] border border-[#DFE5EF] text-[11px] text-[#718096]">
            <span className="flex items-center gap-1">
              <Zap className="w-3 h-3 text-[#E9A65A]" />
              <span className="text-[#163A75] font-semibold">{hardware.gpu_name.replace('NVIDIA GeForce ', '')}</span>
            </span>
            <span className="text-[#DFE5EF]">|</span>
            <span>
              {hardware.used_vram_gb.toFixed(1)}/{hardware.total_vram_gb.toFixed(1)} GB
            </span>
          </div>
        )}
      </div>

      {/* Center: Physical Bounding Box & Mass Properties */}
      <div className="hidden md:flex items-center gap-4 text-[11px] text-[#718096]">
        <div className="flex items-center gap-1.5">
          <Box className="w-3.5 h-3.5 text-[#356AE6]" />
          <span>Bounds:</span>
          <span className="text-[#163A75] font-semibold">
            {bbox.xlen.toFixed(1)} × {bbox.ylen.toFixed(1)} × {bbox.zlen.toFixed(1)} mm
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <span>Vol:</span>
          <span className="text-[#163A75] font-semibold">
            {metrics.volume_cm3.toFixed(2)} cm³
          </span>
        </div>

        {metrics.solid_count !== undefined && metrics.solid_count > 1 && (
          <div className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-[#EAF1FF] text-[#356AE6] text-[10px] font-bold">
            <Layers className="w-3 h-3" />
            <span>{metrics.solid_count} Solids</span>
          </div>
        )}
      </div>

      {/* Right: Explicitly Separated 3D Models vs 2D Drafting Drawings */}
      <div className="flex items-center gap-2">
        {/* SECTION 1: 3D SOLID MODELS */}
        <div className="flex items-center gap-1 bg-[#F7F8FC] p-1 rounded-xl border border-[#DFE5EF]">
          <span className="text-[10px] font-bold text-[#163A75] px-1 uppercase tracking-tight flex items-center gap-1">
            <Box className="w-3 h-3 text-[#356AE6]" />
            <span className="hidden xl:inline">3D Model</span>
          </span>

          {/* 3D STEP */}
          <button
            onClick={() => handleDownload(stepUrl, 'model_3d.step')}
            disabled={!stepUrl}
            className="flex items-center gap-1 px-2 py-0.5 rounded-lg bg-white hover:bg-[#EAF1FF] hover:border-[#356AE6]/40 disabled:opacity-40 text-[#163A75] font-bold transition cursor-pointer border border-[#DFE5EF] text-[11px] shadow-2xs"
            title="Download ISO 10303-21 STEP 3D CAD Solid (In AutoCAD, use IMPORT command to generate native 3DSOLID entities)"
          >
            <FileDown className="w-3 h-3 text-[#356AE6]" />
            <span>3D STEP</span>
          </button>

          {/* 3D DXF */}
          <button
            onClick={() => handleDownload(active3dDxf, 'model_3d.dxf')}
            disabled={!active3dDxf}
            className="flex items-center gap-1 px-2 py-0.5 rounded-lg bg-white hover:bg-sky-50 hover:border-sky-300 disabled:opacity-40 text-[#163A75] font-bold transition cursor-pointer border border-[#DFE5EF] text-[11px] shadow-2xs"
            title="Download AutoCAD 3D DXF Model (Native 3D MESH entities on separate component layers, navigate via 3DORBIT)"
          >
            <Box className="w-3 h-3 text-[#20A69A]" />
            <span>3D DXF</span>
          </button>

          {/* 3D STL */}
          <button
            onClick={() => handleDownload(stlUrl, 'model_3d.stl')}
            disabled={!stlUrl}
            className="flex items-center gap-1 px-2 py-0.5 rounded-lg bg-white hover:bg-emerald-50 hover:border-emerald-300 disabled:opacity-40 text-[#263750] font-semibold transition cursor-pointer border border-[#DFE5EF] text-[11px] shadow-2xs hidden sm:flex"
            title="Download binary STL mesh for CAM and 3D printing"
          >
            <Download className="w-3 h-3 text-emerald-600" />
            <span>STL</span>
          </button>

          {/* 3D GLB */}
          <button
            onClick={() => handleDownload(glbUrl, 'model_3d.glb')}
            disabled={!glbUrl}
            className="flex items-center gap-1 px-2 py-0.5 rounded-lg bg-white hover:bg-purple-50 hover:border-purple-300 disabled:opacity-40 text-[#263750] font-semibold transition cursor-pointer border border-[#DFE5EF] text-[11px] shadow-2xs hidden sm:flex"
            title="Download binary glTF (GLB) with PBR materials"
          >
            <Download className="w-3 h-3 text-purple-600" />
            <span>GLB</span>
          </button>

          {/* PY Script */}
          <button
            onClick={handleDownloadPy}
            disabled={!code}
            className="flex items-center gap-1 px-2 py-0.5 rounded-lg bg-white hover:bg-[#356AE6] hover:text-white disabled:opacity-40 text-[#356AE6] font-bold transition cursor-pointer border border-[#DFE5EF] text-[11px] shadow-2xs"
            title="Download executable CadQuery Python source script"
          >
            <Download className="w-3 h-3" />
            <span>PY</span>
          </button>
        </div>

        {/* SECTION 2: 2D ENGINEERING DRAWINGS */}
        <div className="flex items-center gap-1 bg-[#F7F8FC] p-1 rounded-xl border border-[#DFE5EF]">
          <span className="text-[10px] font-bold text-[#E9A65A] px-1 uppercase tracking-tight flex items-center gap-1">
            <FileText className="w-3 h-3 text-[#E9A65A]" />
            <span className="hidden xl:inline">2D Drafting</span>
          </span>

          {/* 2D DXF Drawing */}
          <button
            onClick={() => handleDownload(active2dDxf, 'model_drawing_2d.dxf')}
            disabled={!active2dDxf}
            className="flex items-center gap-1 px-2 py-0.5 rounded-lg bg-white hover:bg-amber-50 hover:border-amber-300 disabled:opacity-40 text-[#263750] font-semibold transition cursor-pointer border border-[#DFE5EF] text-[11px] shadow-2xs"
            title="Download 2D Engineering Drawing DXF (A4 sheet, multi-view projections, dimensions, BOM, title block)"
          >
            <FileDown className="w-3 h-3 text-[#E9A65A]" />
            <span>2D DXF</span>
          </button>

          {/* 2D DWG Drawing */}
          <button
            onClick={() => {
              if (active2dDwg) {
                handleDownload(active2dDwg, 'model_drawing_2d.dwg');
              } else if (active2dDxf) {
                handleDownload(active2dDxf, 'model_drawing_2d.dxf');
              }
            }}
            disabled={!active2dDwg && !active2dDxf}
            className="flex items-center gap-1 px-2 py-0.5 rounded-lg bg-white hover:bg-[#EAF1FF] disabled:opacity-40 text-[#163A75] font-semibold transition cursor-pointer border border-[#DFE5EF] text-[11px] shadow-2xs"
            title={active2dDwg ? "Download AutoCAD 2D DWG drawing" : "Download AutoCAD 2D Drawing (Native DXF opens in all AutoCAD versions)"}
          >
            <FileDown className="w-3 h-3 text-[#356AE6]" />
            <span>2D DWG</span>
          </button>
        </div>
      </div>
    </div>
  );
};
