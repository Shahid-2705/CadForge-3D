import { CheckCircle2, ChevronDown, Download, Box, Ruler } from 'lucide-react';
import { cadApi } from '../api/cadApi';
import { CompileResult, GenerateResult } from '../types/cad';

const formats: [string, keyof CompileResult][] = [
  ['STEP solid', 'step_url'], ['STL mesh', 'stl_url'], ['GLB preview', 'glb_url'],
  ['3D DXF', 'dxf_3d_url'], ['3D DWG', 'dwg_3d_url'], ['2D DXF drawing', 'dxf_2d_url'],
  ['2D DWG drawing', 'dwg_2d_url'], ['CadQuery Python', 'py_url'],
];

export function ExportMenu({ result, prepare, busy }: {
  result: CompileResult;
  prepare?: (key: keyof CompileResult) => void;
  busy: boolean;
}) {
  const files = { ...result, dxf_3d_url: result.dxf_3d_url || result.dxf_url, dwg_3d_url: result.dwg_3d_url || result.dwg_url };
  return (
    <details className="studio-export" onBlur={(event) => {
      if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
    }} onKeyDown={(event) => {
      if (event.key === 'Escape') {
        event.currentTarget.open = false;
        event.currentTarget.querySelector('summary')?.focus();
      }
    }}>
      <summary aria-label="Export"><Download size={16} /><span>Export</span><ChevronDown size={14} /></summary>
      <div onClick={(event) => { event.currentTarget.closest('details')!.open = false; }}>
        {formats.map(([label, key]) => {
          const path = files[key];
          if (typeof path === 'string') {
            return <a key={key} href={cadApi.getDownloadUrl(path)} download>{label}<Download size={14} /></a>;
          }
          if (!prepare || key.startsWith('dwg')) return null;
          return <button key={key} disabled={busy} onClick={() => prepare(key)}>{label}<Download size={14} /></button>;
        })}
      </div>
    </details>
  );
}

export function TelemetryBar({ title, result, generation }: {
  title: string;
  result: CompileResult;
  generation?: GenerateResult;
}) {
  const box = result.metrics.bounding_box;
  const backend = generation?.inference_backend;
  return (
    <footer className="model-caption">
      <h1 title={title}>{title}</h1>
      <div className="model-meta">
        <span><Ruler size={15} />{[box.xlen, box.ylen, box.zlen].map((value) => Number(value.toFixed(2))).join(' × ')} mm</span>
        <span><Box size={15} />{result.metrics.volume_cm3.toFixed(1)} cm³</span>
        {result.validation?.is_valid && <span><CheckCircle2 size={15} />Validated</span>}
      </div>
      {result.execution_ms > 0 && (
        <div className="model-run">
          {backend && <span>{backend === 'offline_universal_engine' ? 'Offline geometry engine' : backend}</span>}
          {generation?.tokens_per_second ? <span>{generation.tokens_per_second.toFixed(1)} tok/s</span> : null}
          <span>{(result.execution_ms / 1000).toFixed(2)} s</span>
        </div>
      )}
    </footer>
  );
}
