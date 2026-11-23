import React, { useEffect, useRef, useState } from 'react';
import { ParameterSlider } from '../types/cad';
import { Sliders, RotateCcw, Activity, Layers, Wrench, Eye } from 'lucide-react';

interface ParametricSlidersProps {
  parameters: ParameterSlider[];
  onParamChange: (overrides: Record<string, number>) => void;
  isCompiling: boolean;
}

export const ParametricSliders: React.FC<ParametricSlidersProps> = ({
  parameters,
  onParamChange,
  isCompiling,
}) => {
  const [localValues, setLocalValues] = useState<Record<string, number>>({});
  const initialValuesRef = useRef<Record<string, number>>({});
  const debounceTimerRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    const initial: Record<string, number> = {};
    parameters.forEach((p) => {
      initial[p.name] = p.value;
    });
    setLocalValues(initial);
    initialValuesRef.current = initial;
  }, [parameters]);

  const handleChange = (name: string, val: number) => {
    const updated = { ...localValues, [name]: val };
    setLocalValues(updated);

    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }

    debounceTimerRef.current = setTimeout(() => {
      onParamChange(updated);
    }, 150);
  };

  const handleReset = () => {
    setLocalValues(initialValuesRef.current);
    onParamChange(initialValuesRef.current);
  };

  if (parameters.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-6 text-center text-[#718096] bg-white">
        <Sliders className="w-8 h-8 mb-2 opacity-40 text-[#356AE6]" />
        <p className="text-xs font-semibold text-[#163A75]">No AST Parameters Detected</p>
        <p className="text-[11px] text-[#718096] mt-1 max-w-[220px] leading-relaxed">
          Top-level variables in the CadQuery script (e.g. plate_length = 75.0) automatically populate here as live sliders.
        </p>
      </div>
    );
  }

  // Categorize parameters into logical engineering groups
  const categorized: Record<string, ParameterSlider[]> = {
    'General Dimensions': [],
    'Microfluidic Ports & Chamber': [],
    'Fasteners & Hardware': [],
    'Assembly & Views': [],
  };

  parameters.forEach((param) => {
    const n = param.name.toLowerCase();
    if (n.includes('screw') || n.includes('nut') || n.includes('bolt') || n.includes('fastener')) {
      categorized['Fasteners & Hardware'].push(param);
    } else if (
      n.includes('port') ||
      n.includes('chamber') ||
      n.includes('channel') ||
      n.includes('cutout') ||
      n.includes('membrane') ||
      n.includes('oring')
    ) {
      categorized['Microfluidic Ports & Chamber'].push(param);
    } else if (n.includes('exploded') || n.includes('view') || n.includes('gap')) {
      categorized['Assembly & Views'].push(param);
    } else {
      categorized['General Dimensions'].push(param);
    }
  });

  return (
    <div className="flex flex-col h-full bg-white text-[#263750] border-b border-[#DFE5EF]">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-[#DFE5EF] bg-[#F7F8FC]/80">
        <div className="flex items-center gap-2">
          <Sliders className="w-4 h-4 text-[#356AE6]" />
          <span className="text-xs font-bold uppercase tracking-wider text-[#163A75]">
            Parametric Dimensions ({parameters.length})
          </span>
        </div>
        <button
          onClick={handleReset}
          className="flex items-center gap-1 px-2.5 py-1 text-[11px] font-semibold text-[#718096] hover:text-[#163A75] hover:bg-[#EAF1FF] rounded-lg transition"
          title="Reset dimensions to initial script state"
        >
          <RotateCcw className="w-3 h-3" />
          <span>Reset</span>
        </button>
      </div>

      {/* Grouped Sliders List */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {Object.entries(categorized).map(([groupTitle, groupParams]) => {
          if (groupParams.length === 0) return null;
          return (
            <div key={groupTitle} className="space-y-2">
              <span className="text-[10px] font-bold uppercase tracking-wider text-[#718096] font-mono px-1">
                {groupTitle}
              </span>

              <div className="space-y-2">
                {groupParams.map((param) => {
                  const currentVal = localValues[param.name] ?? param.value;
                  const isToggle = param.min_val === 0 && param.max_val === 1 && param.step === 1;

                  return (
                    <div
                      key={param.name}
                      className="p-3 bg-[#F7F8FC] border border-[#DFE5EF] rounded-xl hover:border-[#356AE6]/40 transition group shadow-subtle"
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <label className="text-xs font-mono font-semibold text-[#163A75] truncate pr-2">
                          {param.name}
                        </label>

                        <div className="flex items-center gap-1.5">
                          {isToggle ? (
                            <button
                              onClick={() => handleChange(param.name, currentVal > 0.5 ? 0 : 1)}
                              className={`px-2 py-0.5 text-xs font-mono font-semibold rounded-lg transition ${
                                currentVal > 0.5
                                  ? 'bg-[#356AE6] text-white shadow-sm'
                                  : 'bg-white text-[#718096] border border-[#DFE5EF]'
                              }`}
                            >
                              {currentVal > 0.5 ? 'Active' : 'Off'}
                            </button>
                          ) : (
                            <>
                              <input
                                type="number"
                                step={param.step}
                                min={param.min_val}
                                max={param.max_val}
                                value={currentVal}
                                onChange={(e) => {
                                  const num = parseFloat(e.target.value);
                                  if (!isNaN(num)) handleChange(param.name, num);
                                }}
                                className="w-16 px-1.5 py-0.5 bg-white border border-[#DFE5EF] rounded-lg text-right text-xs font-mono font-semibold text-[#356AE6] focus:outline-none focus:border-[#356AE6]"
                              />
                              <span className="text-[11px] text-[#718096] font-mono w-6">
                                {param.unit || 'mm'}
                              </span>
                            </>
                          )}
                        </div>
                      </div>

                      {/* Range Slider for continuous values */}
                      {!isToggle && (
                        <div className="flex items-center gap-2.5 pt-0.5">
                          <span className="text-[10px] text-[#718096] font-mono w-7 text-right">
                            {param.min_val}
                          </span>
                          <input
                            type="range"
                            min={param.min_val}
                            max={param.max_val}
                            step={param.step}
                            value={currentVal}
                            onChange={(e) => handleChange(param.name, parseFloat(e.target.value))}
                            className="flex-1 h-1.5 bg-[#DFE5EF] rounded-lg appearance-none cursor-pointer accent-[#356AE6] hover:accent-[#2B58C4]"
                          />
                          <span className="text-[10px] text-[#718096] font-mono w-7">
                            {param.max_val}
                          </span>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      {/* Footer Status */}
      <div className="px-4 py-2 border-t border-[#DFE5EF] text-[11px] text-[#718096] flex items-center justify-between font-mono bg-[#F7F8FC]">
        <span className="flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-[#20A69A]"></span>
          <span>Live AST B-Rep Regeneration</span>
        </span>
        <span className="text-[#356AE6] font-semibold">&lt; 250 ms</span>
      </div>
    </div>
  );
};
