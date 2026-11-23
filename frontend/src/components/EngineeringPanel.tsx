import React, { useState } from 'react';
import {
  DesignSpecification,
  FeatureItem,
  FeaturePlan,
  GenerationStep,
  ValidationReport,
} from '../types/cad';
import {
  CheckCircle,
  AlertTriangle,
  XCircle,
  Layers,
  FileText,
  ShieldCheck,
  RotateCcw,
  ChevronDown,
  ChevronRight,
  Info,
  Eye,
  Box,
} from 'lucide-react';

interface EngineeringPanelProps {
  specification?: DesignSpecification;
  featurePlan?: FeaturePlan;
  featureTree: FeatureItem[];
  validation?: ValidationReport;
  history: GenerationStep[];
  attempts: number;
}

export const EngineeringPanel: React.FC<EngineeringPanelProps> = ({
  specification,
  featurePlan,
  featureTree,
  validation,
  history,
  attempts,
}) => {
  const [activeTab, setActiveTab] = useState<'validation' | 'tree' | 'spec' | 'history'>('validation');

  return (
    <div className="flex flex-col h-full bg-white border-t border-[#DFE5EF] text-xs text-[#263750]">
      {/* Navigation tabs */}
      <div className="flex items-center justify-between border-b border-[#DFE5EF] px-3 py-2 bg-[#F7F8FC]">
        <div className="flex items-center gap-1">
          <button
            onClick={() => setActiveTab('validation')}
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-xl transition text-xs font-semibold ${
              activeTab === 'validation'
                ? 'bg-[#356AE6] text-white shadow-sm'
                : 'text-[#718096] hover:text-[#163A75] hover:bg-white'
            }`}
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>B-Rep Validation</span>
            {validation && (
              <span
                className={`text-[9px] px-1.5 py-0.2 rounded-full font-mono font-bold ${
                  validation.is_valid
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-amber-100 text-amber-800'
                }`}
              >
                {validation.b_rep_validity}
              </span>
            )}
          </button>

          <button
            onClick={() => setActiveTab('tree')}
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-xl transition text-xs font-semibold ${
              activeTab === 'tree'
                ? 'bg-[#356AE6] text-white shadow-sm'
                : 'text-[#718096] hover:text-[#163A75] hover:bg-white'
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            <span>Feature Tree ({featureTree.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('spec')}
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-xl transition text-xs font-semibold ${
              activeTab === 'spec'
                ? 'bg-[#356AE6] text-white shadow-sm'
                : 'text-[#718096] hover:text-[#163A75] hover:bg-white'
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Specification</span>
          </button>

          <button
            onClick={() => setActiveTab('history')}
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-xl transition text-xs font-semibold ${
              activeTab === 'history'
                ? 'bg-[#356AE6] text-white shadow-sm'
                : 'text-[#718096] hover:text-[#163A75] hover:bg-white'
            }`}
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Repair Log ({attempts > 1 ? attempts - 1 : 0})</span>
          </button>
        </div>
      </div>

      {/* Tab Contents */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 font-sans">
        {/* 1. OpenCASCADE B-Rep Validation */}
        {activeTab === 'validation' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between p-3.5 rounded-2xl bg-[#F7F8FC] border border-[#DFE5EF] shadow-subtle">
              <div className="flex items-center gap-2.5">
                {validation?.is_valid ? (
                  <CheckCircle className="w-5 h-5 text-[#20A69A]" />
                ) : (
                  <AlertTriangle className="w-5 h-5 text-[#E9A65A]" />
                )}
                <div>
                  <div className="font-bold text-[#163A75]">
                    OpenCASCADE Topology: {validation?.b_rep_validity || 'UNKNOWN'}
                  </div>
                  <div className="text-[11px] text-[#718096]">
                    {validation?.details || 'Validated 3D B-Rep manifold moments and entities.'}
                  </div>
                </div>
              </div>
              <div className="text-right font-mono text-[11px]">
                <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold">
                  STEP Ready: {validation?.step_export_ready ? 'YES' : 'NO'}
                </span>
              </div>
            </div>

            {/* Checklist items */}
            {validation && (
              <div className="grid grid-cols-2 gap-2 text-[11px]">
                {Object.entries(validation.checks).map(([checkName, passed]) => (
                  <div
                    key={checkName}
                    className="p-2.5 rounded-xl bg-white border border-[#DFE5EF] flex items-center justify-between shadow-subtle"
                  >
                    <span className="font-mono text-[#718096] truncate mr-1">
                      {checkName.replace(/_/g, ' ')}
                    </span>
                    {passed ? (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800 font-mono">
                        PASS
                      </span>
                    ) : (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-800 font-mono">
                        FAIL
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* 2. Feature & Assembly Tree */}
        {activeTab === 'tree' && (
          <div className="space-y-2">
            <div className="flex items-center justify-between pb-1">
              <span className="text-xs font-bold uppercase tracking-wider text-[#163A75]">
                Assembly Architecture
              </span>
              <span className="text-[10px] text-[#718096] font-mono">
                {featureTree.length} Identifiable Entities
              </span>
            </div>

            {featureTree.length === 0 ? (
              <div className="p-6 text-center text-[#718096] bg-[#F7F8FC] rounded-2xl border border-[#DFE5EF]">
                <Layers className="w-8 h-8 mx-auto mb-2 opacity-40 text-[#356AE6]" />
                <p className="text-xs font-medium">Single Solid Entity</p>
                <p className="text-[11px] mt-1 text-[#718096]">
                  Assemblies with multiple parts will show here hierarchically.
                </p>
              </div>
            ) : (
              <div className="space-y-1.5">
                {featureTree.map((item, idx) => (
                  <div
                    key={item.id || idx}
                    className="p-2.5 rounded-xl bg-[#F7F8FC] border border-[#DFE5EF] hover:border-[#356AE6]/40 transition flex items-center justify-between shadow-subtle group"
                  >
                    <div className="flex items-center gap-2">
                      <Box className="w-4 h-4 text-[#356AE6]" />
                      <div>
                        <div className="font-semibold text-xs text-[#163A75]">{item.id}</div>
                        <div className="text-[10px] text-[#718096] font-mono capitalize">
                          {item.type || 'Solid Component'}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-white text-[#20A69A] border border-[#DFE5EF] font-mono font-semibold">
                        Solid B-Rep
                      </span>
                      <button
                        className="p-1 rounded text-[#718096] hover:text-[#163A75] hover:bg-white"
                        title="Isolate / View Component"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* 3. Specification & Assumptions */}
        {activeTab === 'spec' && (
          <div className="space-y-3">
            {specification ? (
              <div className="space-y-3">
                <div className="p-3 rounded-xl bg-[#F7F8FC] border border-[#DFE5EF] space-y-1.5">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-[#718096] font-mono">
                    Part Name &amp; Category
                  </span>
                  <div className="text-sm font-bold text-[#163A75]">{specification.part_name}</div>
                  <div className="text-xs text-[#718096]">{specification.category}</div>
                </div>

                <div className="p-3 rounded-xl bg-[#F7F8FC] border border-[#DFE5EF] space-y-1.5">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-[#718096] font-mono">
                    Engineering Assumptions
                  </span>
                  <ul className="list-disc list-inside text-xs text-[#263750] space-y-1">
                    {specification.assumptions.map((assump, i) => (
                      <li key={i} className="leading-relaxed">{assump}</li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <div className="p-6 text-center text-[#718096] bg-[#F7F8FC] rounded-2xl border border-[#DFE5EF]">
                <FileText className="w-8 h-8 mx-auto mb-2 opacity-40 text-[#356AE6]" />
                <p className="text-xs">No formal specification recorded</p>
              </div>
            )}
          </div>
        )}

        {/* 4. Repair History Log */}
        {activeTab === 'history' && (
          <div className="space-y-2">
            {history.length === 0 ? (
              <div className="p-6 text-center text-[#718096] bg-[#F7F8FC] rounded-2xl border border-[#DFE5EF]">
                <CheckCircle className="w-8 h-8 mx-auto mb-2 text-[#20A69A]" />
                <p className="text-xs font-semibold text-[#163A75]">Zero Repair Needed</p>
                <p className="text-[11px] text-[#718096] mt-1">
                  Synthesized with 100% first-pass B-Rep validity.
                </p>
              </div>
            ) : (
              history.map((step, idx) => (
                <div
                  key={idx}
                  className="p-3 rounded-xl bg-[#F7F8FC] border border-[#DFE5EF] space-y-1.5 text-xs"
                >
                  <div className="flex items-center justify-between font-mono text-[10px] text-[#718096]">
                    <span>Pass #{idx + 1}</span>
                    <span className="text-[#356AE6] font-semibold">{step.action}</span>
                  </div>
                  <div className="text-xs text-[#263750]">{step.error || (step.success ? 'Synthesized manifold B-Rep solid' : 'Execution fault')}</div>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
};
