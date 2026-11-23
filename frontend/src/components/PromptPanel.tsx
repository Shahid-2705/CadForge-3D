import React, { useState } from 'react';
import {
  Sparkles,
  Cpu,
  Layers,
  HelpCircle,
  Upload,
  ChevronRight,
  BrainCircuit,
  Wrench,
  CheckCircle2,
  FileCode,
  Image as ImageIcon,
  Compass,
  Sliders,
  Send,
  Zap,
} from 'lucide-react';
import { ClarifyQuestion, ModelInfo, PresetModel, SketchAnalysis } from '../types/cad';
import { cadApi } from '../api/cadApi';

interface PromptPanelProps {
  prompt: string;
  setPrompt: (p: string) => void;
  onGenerate: (proactiveCheck: boolean) => void;
  isGenerating: boolean;
  generationStage?: string;
  presets: Record<string, PresetModel>;
  onSelectPreset: (presetKey: string) => void;
  clarificationQuestions: ClarifyQuestion[];
  clarificationAnswers: Record<string, any>;
  onAnswerClarification: (id: string, val: any) => void;
  onSubmitClarified: () => void;
  aiThought?: string;
  referenceImage?: string;
  setReferenceImage: (img?: string) => void;
  models: ModelInfo[];
  selectedModel: string;
  setSelectedModel: (m: string) => void;
  selectedBackend: string;
  setSelectedBackend: (b: string) => void;
}

const INSPIRATION_PROMPTS = [
  {
    category: 'BioMEMS',
    label: 'BBB Two-Layer Chip',
    prompt: 'Replicate the BBB-on-chip design: two-layer straight channel with mixed port orientation, L=10mm, W=4mm, wc=0.5mm, vertical ports V-IN/V-OUT, side ports B-IN/B-OUT, 0.4um PET membrane, and sealing O-rings.',
  },
  {
    category: 'Fixture',
    label: '5-Layer PMMA Fixture',
    prompt: 'Create a 5-layer PMMA fixture for a Blood-Brain Barrier (BBB) microfluidic chip with 4 M3 corner screws, 2 vertical vascular ports, and 2 lateral brain ports.',
  },
  {
    category: 'Motion',
    label: 'Involute Spur Gear',
    prompt: 'Create a parametric spur gear with 20 teeth, module 2.0, face width 15mm, and a 12mm keyed bore.',
  },
  {
    category: 'Bearings',
    label: 'Flanged Bearing Mount',
    prompt: 'Design a 4-bolt flanged bearing housing for a 52mm OD bearing with 72mm bolt circle.',
  },
  {
    category: 'Thermal',
    label: 'Extrusion Heatsink',
    prompt: 'Design a 70x50mm aluminium heatsink with 8 thin cooling fins and PCB standoff mounting holes.',
  },
];

export const PromptPanel: React.FC<PromptPanelProps> = ({
  prompt,
  setPrompt,
  onGenerate,
  isGenerating,
  generationStage,
  presets,
  onSelectPreset,
  clarificationQuestions,
  clarificationAnswers,
  onAnswerClarification,
  onSubmitClarified,
  aiThought,
  referenceImage,
  setReferenceImage,
  models,
  selectedModel,
  setSelectedModel,
  selectedBackend,
  setSelectedBackend,
}) => {
  const [proactiveAudit, setProactiveAudit] = useState<boolean>(true);
  const [showThought, setShowThought] = useState<boolean>(false);
  const [sketchAnalysis, setSketchAnalysis] = useState<SketchAnalysis | null>(null);
  const [isUploadingSketch, setIsUploadingSketch] = useState<boolean>(false);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploadingSketch(true);
    try {
      const analysis = await cadApi.uploadSketch(file);
      setSketchAnalysis(analysis);
      setPrompt(
        `Design ${analysis.detected_object} with dimensions ${JSON.stringify(
          analysis.explicit_dimensions
        )}`
      );
    } catch (err) {
      console.error('Sketch analysis error:', err);
    } finally {
      setIsUploadingSketch(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white text-[#263750] border-r border-[#DFE5EF] overflow-hidden">
      {/* Panel Header */}
      <div className="px-4 py-3.5 border-b border-[#DFE5EF] bg-[#F7F8FC]/80 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-[#EAF1FF] border border-[#356AE6]/20 flex items-center justify-center shadow-subtle">
            <BrainCircuit className="w-4 h-4 text-[#356AE6]" />
          </div>
          <div>
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#163A75]">
              AI Generative Kernel
            </h2>
            <p className="text-[10px] text-[#718096] font-mono">CadQuery 2.8+ / OpenCASCADE</p>
          </div>
        </div>
        <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#EAF1FF] text-[#356AE6] border border-[#356AE6]/30 font-semibold font-mono">
          Deterministic B-Rep
        </span>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {/* Prominent Prompt Input Box */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label className="text-xs font-semibold text-[#163A75] flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-[#356AE6]" />
              <span>Natural Language Prompt</span>
            </label>
            <span className="text-[10px] font-mono text-[#718096]">Autonomous CAD Engine</span>
          </div>

          <div className="relative rounded-2xl border border-[#DFE5EF] bg-[#F7F8FC] focus-within:border-[#356AE6] focus-within:bg-white focus-within:ring-2 focus-within:ring-[#356AE6]/10 transition-all p-3 shadow-subtle">
            <textarea
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Describe the mechanical component you want to build (e.g., Blood-Brain Barrier microfluidic chip with vertical ports, spur gear, bearing mount)..."
              rows={4}
              className="w-full bg-transparent text-xs text-[#263750] placeholder-[#718096] focus:outline-none resize-none leading-relaxed font-sans"
            />

            <div className="flex items-center justify-between pt-2 border-t border-[#DFE5EF]/60 mt-1">
              {/* Sketch Upload Pill */}
              <label className="flex items-center gap-1.5 px-2.5 py-1 text-[11px] font-medium text-[#718096] hover:text-[#163A75] hover:bg-[#EAF1FF] rounded-lg cursor-pointer transition">
                <Upload className="w-3.5 h-3.5 text-[#356AE6]" />
                <span>{isUploadingSketch ? 'Analyzing...' : 'Reference Sketch'}</span>
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleFileUpload}
                  className="hidden"
                />
              </label>

              {/* Generate Button */}
              <button
                onClick={() => onGenerate(proactiveAudit)}
                disabled={isGenerating || !prompt.trim()}
                className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-semibold rounded-xl bg-[#356AE6] hover:bg-[#2B58C4] disabled:opacity-50 text-white shadow-card transition-all cursor-pointer"
              >
                <Zap className={`w-3.5 h-3.5 fill-current ${isGenerating ? 'animate-bounce' : ''}`} />
                <span>{isGenerating ? 'Synthesizing...' : 'Generate CAD'}</span>
              </button>
            </div>
          </div>
        </div>

        {/* Proactive Intent Audit / Clarifications */}
        {clarificationQuestions.length > 0 && (
          <div className="p-3.5 rounded-2xl bg-[#EAF1FF] border border-[#356AE6]/30 space-y-3 shadow-subtle">
            <div className="flex items-center gap-2 text-xs font-bold text-[#163A75]">
              <HelpCircle className="w-4 h-4 text-[#356AE6]" />
              <span>Engineering Design Intent Clarification</span>
            </div>
            <p className="text-[11px] text-[#718096]">
              Please specify the following design parameters before OpenCASCADE solid synthesis:
            </p>

            <div className="space-y-2">
              {clarificationQuestions.map((q) => (
                <div key={q.id} className="text-xs space-y-1">
                  <label className="text-[11px] font-medium text-[#263750]">{q.question}</label>
                  {q.options && q.options.length > 0 ? (
                    <div className="flex flex-wrap gap-1">
                      {q.options.map((opt) => (
                        <button
                          key={opt}
                          onClick={() => onAnswerClarification(q.id, opt)}
                          className={`px-2 py-0.5 text-[11px] rounded-lg transition ${
                            clarificationAnswers[q.id] === opt
                              ? 'bg-[#356AE6] text-white font-semibold'
                              : 'bg-white text-[#718096] border border-[#DFE5EF] hover:border-[#356AE6]'
                          }`}
                        >
                          {opt}
                        </button>
                      ))}
                    </div>
                  ) : (
                    <input
                      type="text"
                      value={clarificationAnswers[q.id] || ''}
                      onChange={(e) => onAnswerClarification(q.id, e.target.value)}
                      className="w-full px-2.5 py-1 text-xs bg-white border border-[#DFE5EF] rounded-lg text-[#263750] focus:outline-none focus:border-[#356AE6]"
                    />
                  )}
                </div>
              ))}
            </div>

            <button
              onClick={onSubmitClarified}
              className="w-full py-1.5 bg-[#356AE6] text-white text-xs font-semibold rounded-xl hover:bg-[#2B58C4] shadow-sm transition"
            >
              Confirm Specifications &amp; Build Solid
            </button>
          </div>
        )}

        {/* Quick Engineering Presets Library */}
        <div className="space-y-2 pt-1">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#163A75] uppercase tracking-wider">
              Component Library ({Object.keys(presets).length})
            </span>
            <span className="text-[10px] text-[#718096] font-mono">1-Click Load</span>
          </div>

          <div className="grid grid-cols-1 gap-2">
            {Object.entries(presets).map(([key, item]) => {
              const isBBB = key.includes('bbb');
              return (
                <div
                  key={key}
                  onClick={() => onSelectPreset(key)}
                  className={`p-2.5 rounded-xl border transition-all cursor-pointer card-hover ${
                    isBBB
                      ? 'bg-[#EAF1FF]/70 border-[#356AE6]/40 hover:border-[#356AE6]'
                      : 'bg-white border-[#DFE5EF] hover:border-[#356AE6]/50'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-semibold text-[#163A75] truncate">
                      {item.title}
                    </span>
                    <span
                      className={`text-[9px] px-1.5 py-0.5 rounded-full font-mono uppercase font-semibold ${
                        isBBB
                          ? 'bg-[#356AE6] text-white'
                          : 'bg-[#F7F8FC] text-[#718096] border border-[#DFE5EF]'
                      }`}
                    >
                      {item.category || 'CAD'}
                    </span>
                  </div>
                  <p className="text-[11px] text-[#718096] line-clamp-2 leading-relaxed">
                    {item.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>

        {/* Quick Inspiration Prompts */}
        <div className="space-y-2 pt-2">
          <span className="text-xs font-bold text-[#163A75] uppercase tracking-wider">
            Inspiration Prompts
          </span>
          <div className="flex flex-wrap gap-1.5">
            {INSPIRATION_PROMPTS.map((insp, idx) => (
              <button
                key={idx}
                onClick={() => setPrompt(insp.prompt)}
                className="px-2.5 py-1 text-[11px] font-medium rounded-lg bg-[#F7F8FC] hover:bg-[#EAF1FF] text-[#263750] border border-[#DFE5EF] hover:border-[#356AE6]/40 transition text-left"
              >
                <span className="text-[#356AE6] font-semibold mr-1">[{insp.category}]</span>
                <span>{insp.label}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Model & Hardware Telemetry Footer */}
      <div className="p-3 border-t border-[#DFE5EF] bg-[#F7F8FC] text-[11px] text-[#718096] font-mono flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          <Cpu className="w-3.5 h-3.5 text-[#356AE6]" />
          <span>Local Engine</span>
        </div>
        <span className="font-semibold text-[#163A75]">OpenCASCADE / RTX 5060</span>
      </div>
    </div>
  );
};
