import React, { useEffect, useState } from 'react';
import { RotateCcw, SlidersHorizontal } from 'lucide-react';
import { ParameterSlider } from '../types/cad';

interface ParametricSlidersProps {
  parameters: ParameterSlider[];
  onParamChange: (overrides: Record<string, number>) => void;
  isCompiling: boolean;
}

export function ParametricSliders({ parameters, onParamChange, isCompiling }: ParametricSlidersProps) {
  const [draft, setDraft] = useState<Record<string, string>>({});

  useEffect(() => { setDraft({}); }, [parameters]);

  if (!parameters.length) {
    return (
      <div className="inspector-empty">
        <SlidersHorizontal size={22} />
        <strong>No editable dimensions</strong>
        <p>Load an example or generate a model to edit its CadQuery parameters.</p>
      </div>
    );
  }

  const overrides: Record<string, number> = {};
  let invalid = false;
  for (const parameter of parameters) {
    const value = draft[parameter.name];
    if (value === undefined) continue;
    const number = Number(value);
    if (!value.trim() || !Number.isFinite(number) || number < parameter.min_val || number > parameter.max_val) {
      invalid = true;
    } else if (number !== parameter.value) {
      overrides[parameter.name] = number;
    }
  }
  const changes = Object.keys(overrides).length;
  const edit = (name: string, value: string) => setDraft((previous) => ({ ...previous, [name]: value }));

  return (
    <form className="parametric-panel" onSubmit={(event) => {
      event.preventDefault();
      if (!invalid && changes && !isCompiling) onParamChange(overrides);
    }}>
      <div className="parametric-list">
        {parameters.map((parameter) => {
          const { name, min_val, max_val, step, unit } = parameter;
          const label = name.replace(/_/g, ' ');
          const value = draft[name] ?? String(parameter.value);
          const toggle = min_val === 0 && max_val === 1 && step === 1;
          const fieldId = `parameter-${name}`;
          return (
            <div className="parametric-row" key={name}>
              <div>
                <label htmlFor={fieldId} title={name}>{label}</label>
                {toggle ? (
                  <input id={fieldId} type="checkbox" checked={Number(value) === 1} disabled={isCompiling}
                    onChange={(event) => edit(name, event.target.checked ? '1' : '0')} />
                ) : (
                  <span className="parameter-value">
                    <input id={fieldId} type="number" min={min_val} max={max_val} step="any" value={value}
                      disabled={isCompiling} onChange={(event) => edit(name, event.target.value)} />
                    {unit}
                  </span>
                )}
              </div>
              {!toggle && (
                <input type="range" aria-label={`Adjust ${label}`}
                  min={Number((parameter.value - Math.floor((parameter.value - min_val) / step) * step).toFixed(6))}
                  max={max_val} step={step} value={value || parameter.value}
                  disabled={isCompiling} onChange={(event) => edit(name, event.target.value)} />
              )}
            </div>
          );
        })}
      </div>
      <div className="parametric-actions">
        <button type="button" className="studio-icon" aria-label="Discard dimension edits" title="Discard dimension edits"
          disabled={isCompiling || !Object.keys(draft).length} onClick={() => setDraft({})}><RotateCcw size={15} /></button>
        <button className="studio-primary" type="submit" disabled={isCompiling || invalid || !changes}>
          {isCompiling ? 'Working…' : changes ? `Apply ${changes} ${changes === 1 ? 'change' : 'changes'}` : 'Apply dimensions'}
        </button>
      </div>
    </form>
  );
}
