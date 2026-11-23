import React, { useEffect, useState } from 'react';
import { cadApi } from './api/cadApi';
import {
  CADMetrics,
  ClarifyQuestion,
  DesignSpecification,
  FeatureItem,
  FeaturePlan,
  GenerationStep,
  HardwareStatus,
  ModelInfo,
  ParameterSlider,
  PresetModel,
  ValidationReport,
} from './types/cad';
import { PromptPanel } from './components/PromptPanel';
import { Viewport3D, BgThemeKey } from './components/Viewport3D';
import { ParametricSliders } from './components/ParametricSliders';
import { CodeEditorPane } from './components/CodeEditorPane';
import { EngineeringPanel } from './components/EngineeringPanel';
import { TelemetryBar } from './components/TelemetryBar';
import {
  Box,
  Cpu,
  HardDrive,
  ShieldCheck,
  Layers,
  Sliders,
  Terminal,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  ChevronDown,
  Sparkles,
  Zap,
  FolderDown,
  HelpCircle,
  FileCode,
  Download,
} from 'lucide-react';

export const App: React.FC = () => {
  // Application State
  const [prompt, setPrompt] = useState<string>('');
  const [code, setCode] = useState<string>('');
  const [parameters, setParameters] = useState<ParameterSlider[]>([]);
  const [metrics, setMetrics] = useState<CADMetrics>({
    bounding_box: { xlen: 0, ylen: 0, zlen: 0, xmin: 0, ymin: 0, zmin: 0, xmax: 0, ymax: 0, zmax: 0 },
    volume_cm3: 0,
    volume_mm3: 0,
    surface_area_mm2: 0,
    is_watertight: false,
    face_count: 0,
    edge_count: 0,
  });

  const [validation, setValidation] = useState<ValidationReport | undefined>();
  const [specification, setSpecification] = useState<DesignSpecification | undefined>();
  const [featurePlan, setFeaturePlan] = useState<FeaturePlan | undefined>();
  const [featureTree, setFeatureTree] = useState<FeatureItem[]>([]);
  const [history, setHistory] = useState<GenerationStep[]>([]);

  const [stepUrl, setStepUrl] = useState<string | undefined>();
  const [stlUrl, setStlUrl] = useState<string | undefined>();
  const [glbUrl, setGlbUrl] = useState<string | undefined>();
  const [glbBase64, setGlbBase64] = useState<string | undefined>();
  const [dxf3dUrl, setDxf3dUrl] = useState<string | undefined>();
  const [dwg3dUrl, setDwg3dUrl] = useState<string | undefined>();
  const [dwg3dStatus, setDwg3dStatus] = useState<string | undefined>();
  const [dxf2dUrl, setDxf2dUrl] = useState<string | undefined>();
  const [dwg2dUrl, setDwg2dUrl] = useState<string | undefined>();
  const [dwg2dStatus, setDwg2dStatus] = useState<string | undefined>();
  const [dwgUrl, setDwgUrl] = useState<string | undefined>();
  const [dxfUrl, setDxfUrl] = useState<string | undefined>();
  const [pyUrl, setPyUrl] = useState<string | undefined>();

  const [isCompiling, setIsCompiling] = useState<boolean>(false);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [generationStage, setGenerationStage] = useState<string>('Ready');
  const [executionMs, setExecutionMs] = useState<number>(0);
  const [attempts, setAttempts] = useState<number>(1);
  const [error, setError] = useState<string | undefined>();
  const [errorLine, setErrorLine] = useState<number | undefined>();
  const [aiThought, setAiThought] = useState<string | undefined>();
  const [referenceImage, setReferenceImage] = useState<string | undefined>();

  // Current Active Design Title
  const [designTitle, setDesignTitle] = useState<string>('BBB-on-Chip (Two-Layer Mixed Port)');

  // Hardware and Models
  const [hardware, setHardware] = useState<HardwareStatus | undefined>();
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [selectedBackend, setSelectedBackend] = useState<string>('ollama');
  const [selectedModel, setSelectedModel] = useState<string>('qwen2.5-coder:7b');
  const [tokensPerSec, setTokensPerSec] = useState<number | undefined>();

  // Presets and Clarifications
  const [presets, setPresets] = useState<Record<string, PresetModel>>({});
  const [clarificationQuestions, setClarificationQuestions] = useState<ClarifyQuestion[]>([]);
  const [clarificationAnswers, setClarificationAnswers] = useState<Record<string, any>>({});

  // Layout Controls
  const [showLeftSidebar, setShowLeftSidebar] = useState<boolean>(true);
  const [showRightSidebar, setShowRightSidebar] = useState<boolean>(true);
  const [showHeroBanner, setShowHeroBanner] = useState<boolean>(false);
  const [rightTab, setRightTab] = useState<'both' | 'sliders' | 'code' | 'engineering'>('both');
  const [bgTheme, setBgTheme] = useState<BgThemeKey>('studio');

  // Load presets, models, and hardware on startup
  useEffect(() => {
    cadApi.getPresets().then((data) => {
      setPresets(data);
      // Automatically load the reference BBB chip on startup
      if (data && data.bbb_chip_two_layer) {
        loadPreset('bbb_chip_two_layer', data.bbb_chip_two_layer);
      } else if (data && data.bbb_microfluidic) {
        loadPreset('bbb_microfluidic', data.bbb_microfluidic);
      } else if (data && data.spur_gear) {
        loadPreset('spur_gear', data.spur_gear);
      }
    });

    cadApi.getHardware().then(setHardware).catch(() => {});
    cadApi.getModels().then(setModels).catch(() => {});

    const timer = setInterval(() => {
      cadApi.getHardware().then(setHardware).catch(() => {});
    }, 4000);
    return () => clearInterval(timer);
  }, []);

  const loadPreset = async (key: string, presetItem: PresetModel) => {
    setDesignTitle(presetItem.title);
    setPrompt(presetItem.prompt);
    setCode(presetItem.code);
    setIsCompiling(true);
    setError(undefined);
    setErrorLine(undefined);

    try {
      const res = await cadApi.compile(presetItem.code);
      if (res.success) {
        setParameters(res.parameters);
        setMetrics(res.metrics);
        setValidation(res.validation);
        if (res.feature_tree && res.feature_tree.length > 0) {
          setFeatureTree(res.feature_tree);
        }
        setStepUrl(res.step_url);
        setStlUrl(res.stl_url);
        setGlbUrl(res.glb_url);
        setGlbBase64(res.glb_base64);
        setDxf3dUrl(res.dxf_3d_url);
        setDwg3dUrl(res.dwg_3d_url);
        setDwg3dStatus(res.dwg_3d_status);
        setDxf2dUrl(res.dxf_2d_url);
        setDwg2dUrl(res.dwg_2d_url);
        setDwg2dStatus(res.dwg_2d_status);
        setDwgUrl(res.dwg_url);
        setDxfUrl(res.dxf_url);
        setPyUrl(res.py_url);
        setExecutionMs(res.execution_ms);
      } else {
        setError(res.traceback || res.error_type);
        setErrorLine(res.line_number);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setIsCompiling(false);
    }
  };

  const handleSelectPreset = (key: string) => {
    if (presets[key]) {
      loadPreset(key, presets[key]);
    }
  };

  // Re-compile from code editor
  const handleRecompile = async () => {
    setIsCompiling(true);
    setError(undefined);
    setErrorLine(undefined);

    try {
      const res = await cadApi.compile(code);
      if (res.success) {
        setParameters(res.parameters);
        setMetrics(res.metrics);
        setValidation(res.validation);
        if (res.feature_tree && res.feature_tree.length > 0) {
          setFeatureTree(res.feature_tree);
        }
        setStepUrl(res.step_url);
        setStlUrl(res.stl_url);
        setGlbUrl(res.glb_url);
        setGlbBase64(res.glb_base64);
        setDxf3dUrl(res.dxf_3d_url);
        setDwg3dUrl(res.dwg_3d_url);
        setDwg3dStatus(res.dwg_3d_status);
        setDxf2dUrl(res.dxf_2d_url);
        setDwg2dUrl(res.dwg_2d_url);
        setDwg2dStatus(res.dwg_2d_status);
        setDwgUrl(res.dwg_url);
        setDxfUrl(res.dxf_url);
        setPyUrl(res.py_url);
        setExecutionMs(res.execution_ms);
      } else {
        setError(res.traceback || res.error_type);
        setErrorLine(res.line_number);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setIsCompiling(false);
    }
  };

  // Live slider change (<200ms recompile)
  const handleParamChange = async (overrides: Record<string, number>) => {
    setIsCompiling(true);
    try {
      const res = await cadApi.compile(code, overrides);
      if (res.success) {
        setCode(res.code);
        setParameters(res.parameters);
        setMetrics(res.metrics);
        setValidation(res.validation);
        if (res.feature_tree && res.feature_tree.length > 0) {
          setFeatureTree(res.feature_tree);
        }
        setStepUrl(res.step_url);
        setStlUrl(res.stl_url);
        setGlbUrl(res.glb_url);
        setGlbBase64(res.glb_base64);
        setDxf3dUrl(res.dxf_3d_url);
        setDwg3dUrl(res.dwg_3d_url);
        setDwg3dStatus(res.dwg_3d_status);
        setDxf2dUrl(res.dxf_2d_url);
        setDwg2dUrl(res.dwg_2d_url);
        setDwg2dStatus(res.dwg_2d_status);
        setDwgUrl(res.dwg_url);
        setDxfUrl(res.dxf_url);
        setPyUrl(res.py_url);
        setExecutionMs(res.execution_ms);
        setError(undefined);
        setErrorLine(undefined);
      }
    } catch (err: any) {
      console.error('Slider update error:', err);
    } finally {
      setIsCompiling(false);
    }
  };

  // Generate model
  const handleGenerate = async (proactiveCheck: boolean) => {
    if (!prompt.trim()) return;

    if (proactiveCheck) {
      try {
        const audit = await cadApi.clarify(prompt);
        if (audit.needs_clarification && audit.questions.length > 0) {
          setClarificationQuestions(audit.questions);
          const initialAnswers: Record<string, any> = {};
          audit.questions.forEach((q) => {
            initialAnswers[q.id] = q.default_value;
          });
          setClarificationAnswers(initialAnswers);
          return;
        }
      } catch (err) {
        console.warn('Audit failed, proceeding:', err);
      }
    }

    runGeneration();
  };

  const runGeneration = async () => {
    setIsGenerating(true);
    setIsCompiling(true);
    setError(undefined);
    setErrorLine(undefined);
    setClarificationQuestions([]);
    setGenerationStage('Extracting geometric features...');

    try {
      setGenerationStage('Synthesizing parametric B-Rep solid...');
      const res = await cadApi.generate(
        prompt,
        true,
        clarificationAnswers,
        referenceImage,
        selectedBackend,
        selectedModel
      );

      setGenerationStage('Validating OpenCASCADE topology...');
      if (res.success) {
        setCode(res.code);
        setParameters(res.parameters);
        setMetrics(res.metrics);
        setValidation(res.validation);
        setSpecification(res.specification);
        setFeaturePlan(res.feature_plan);
        setFeatureTree(res.feature_tree || []);
        setHistory(res.history || []);
        setStepUrl(res.step_url);
        setStlUrl(res.stl_url);
        setGlbUrl(res.glb_url);
        setGlbBase64(res.glb_base64);
        setDxf3dUrl(res.dxf_3d_url);
        setDwg3dUrl(res.dwg_3d_url);
        setDwg3dStatus(res.dwg_3d_status);
        setDxf2dUrl(res.dxf_2d_url);
        setDwg2dUrl(res.dwg_2d_url);
        setDwg2dStatus(res.dwg_2d_status);
        setDwgUrl(res.dwg_url);
        setDxfUrl(res.dxf_url);
        setPyUrl(res.py_url);
        setExecutionMs(res.execution_ms);
        setAttempts(res.attempts);
        setAiThought(res.thought);
        setTokensPerSec(res.tokens_per_second);
        if (res.specification?.part_name) {
          setDesignTitle(res.specification.part_name);
        }
      } else {
        setError(res.traceback || res.error_type);
        setHistory(res.history || []);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setIsGenerating(false);
      setIsCompiling(false);
      setGenerationStage('Ready');
    }
  };

  return (
    <div className="flex flex-col h-screen w-screen bg-[#F7F8FC] text-[#263750] overflow-hidden font-sans">
      {/* Studio Header Bar */}
      <header className="h-14 border-b border-[#DFE5EF] bg-white px-4 flex items-center justify-between z-30 shadow-subtle shrink-0">
        {/* Left: Brand Identity & Active Design Badge */}
        <div className="flex items-center gap-3">
          {/* CadForge-3D Wordmark */}
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#356AE6] to-[#163A75] flex items-center justify-center shadow-md shadow-[#356AE6]/20">
              <Box className="w-5 h-5 text-white stroke-[2.2]" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-display font-bold text-base tracking-tight text-[#163A75]">
                  CadForge-3D
                </span>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#EAF1FF] text-[#356AE6] border border-[#356AE6]/30 font-semibold">
                  Studio 2.5
                </span>
              </div>
              <p className="text-[10px] text-[#718096] -mt-0.5 font-medium">
                AI Computational Parametric CAD
              </p>
            </div>
          </div>

          <div className="h-5 w-[1px] bg-[#DFE5EF] mx-1 hidden sm:block" />

          {/* Active Model Pill */}
          <div className="hidden md:flex items-center gap-2 px-3 py-1 rounded-xl bg-[#F7F8FC] border border-[#DFE5EF]">
            <span className="w-2 h-2 rounded-full bg-[#20A69A]"></span>
            <span className="text-xs font-semibold text-[#163A75] max-w-[240px] truncate">
              {designTitle}
            </span>
          </div>
        </div>

        {/* Center: Hero Showcase Toggle Pill */}
        <div className="hidden lg:flex items-center gap-2">
          <button
            onClick={() => setShowHeroBanner(!showHeroBanner)}
            className={`flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold transition-all ${
              showHeroBanner
                ? 'bg-[#356AE6] text-white shadow-sm'
                : 'bg-[#F7F8FC] text-[#718096] hover:text-[#163A75] border border-[#DFE5EF]'
            }`}
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Showcase Manifesto</span>
          </button>
        </div>

        {/* Right: Hardware Profile & View Modes */}
        <div className="flex items-center gap-3">
          {/* Real RTX Hardware Pill */}
          {hardware && (
            <div className="hidden xl:flex items-center gap-2 text-xs font-mono px-3 py-1 rounded-xl bg-[#F7F8FC] border border-[#DFE5EF] text-[#718096]">
              <HardDrive className="w-3.5 h-3.5 text-[#20A69A]" />
              <span className="font-semibold text-[#163A75]">RTX 5060</span>
              <span className="text-[#DFE5EF]">|</span>
              <span>{hardware.used_vram_gb.toFixed(1)} / {hardware.total_vram_gb.toFixed(1)} GB VRAM</span>
            </div>
          )}

          {/* Background Lighting Pill */}
          <div className="flex items-center bg-[#F7F8FC] rounded-xl p-0.5 border border-[#DFE5EF] text-xs">
            <button
              onClick={() => setBgTheme('studio')}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all ${
                bgTheme === 'studio'
                  ? 'bg-white text-[#163A75] font-bold shadow-sm'
                  : 'text-[#718096] hover:text-[#163A75]'
              }`}
              title="Studio Soft Blue Light"
            >
              Studio
            </button>
            <button
              onClick={() => setBgTheme('clean')}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all ${
                bgTheme === 'clean'
                  ? 'bg-white text-[#163A75] font-bold shadow-sm'
                  : 'text-[#718096] hover:text-[#163A75]'
              }`}
              title="Clean White Light"
            >
              White
            </button>
            <button
              onClick={() => setBgTheme('warm')}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all ${
                bgTheme === 'warm'
                  ? 'bg-white text-[#163A75] font-bold shadow-sm'
                  : 'text-[#718096] hover:text-[#163A75]'
              }`}
              title="Warm Linen Light"
            >
              Warm
            </button>
          </div>

          {/* Right Pane View Switcher */}
          <div className="flex items-center bg-[#F7F8FC] rounded-xl p-0.5 border border-[#DFE5EF] text-xs">
            <button
              onClick={() => setRightTab('both')}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all ${
                rightTab === 'both' ? 'bg-[#356AE6] text-white font-bold shadow-sm' : 'text-[#718096] hover:text-[#163A75]'
              }`}
            >
              Split
            </button>
            <button
              onClick={() => setRightTab('sliders')}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all ${
                rightTab === 'sliders' ? 'bg-[#356AE6] text-white font-bold shadow-sm' : 'text-[#718096] hover:text-[#163A75]'
              }`}
            >
              Sliders
            </button>
            <button
              onClick={() => setRightTab('code')}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all ${
                rightTab === 'code' ? 'bg-[#356AE6] text-white font-bold shadow-sm' : 'text-[#718096] hover:text-[#163A75]'
              }`}
            >
              Code
            </button>
            <button
              onClick={() => setRightTab('engineering')}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all flex items-center gap-1 ${
                rightTab === 'engineering' ? 'bg-[#356AE6] text-white font-bold shadow-sm' : 'text-[#718096] hover:text-[#163A75]'
              }`}
            >
              <ShieldCheck className="w-3.5 h-3.5 text-[#20A69A]" />
              <span>Audit</span>
            </button>
          </div>

          {/* Toggle Sidebar buttons */}
          <div className="flex items-center gap-1 border-l border-[#DFE5EF] pl-2">
            <button
              onClick={() => setShowLeftSidebar(!showLeftSidebar)}
              className={`p-1.5 rounded-lg border transition ${
                showLeftSidebar
                  ? 'bg-white border-[#DFE5EF] text-[#163A75]'
                  : 'bg-[#F7F8FC] border-[#DFE5EF] text-[#718096]'
              }`}
              title="Toggle Left AI Assistant"
            >
              {showLeftSidebar ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
            </button>

            <button
              onClick={() => setShowRightSidebar(!showRightSidebar)}
              className={`p-1.5 rounded-lg border transition ${
                showRightSidebar
                  ? 'bg-white border-[#DFE5EF] text-[#163A75]'
                  : 'bg-[#F7F8FC] border-[#DFE5EF] text-[#718096]'
              }`}
              title="Toggle Right Parametric / Code Drawer"
            >
              {showRightSidebar ? <PanelRightClose className="w-4 h-4" /> : <PanelRightOpen className="w-4 h-4" />}
            </button>
          </div>
        </div>
      </header>

      {/* Hero Showcase Banner (Collapsible Awwwards-inspired Storytelling) */}
      {showHeroBanner && (
        <div className="bg-gradient-to-r from-[#EAF1FF] via-[#F7F8FC] to-white border-b border-[#DFE5EF] px-8 py-5 flex items-center justify-between shrink-0 transition-all">
          <div className="space-y-1 max-w-3xl">
            <div className="inline-flex items-center gap-2 px-3 py-0.5 rounded-full bg-white border border-[#DFE5EF] text-[11px] font-mono text-[#356AE6] font-semibold">
              <span>Show, Don't Tell — Next-Gen CAD</span>
            </div>
            <h2 className="font-display font-bold text-2xl text-[#163A75] tracking-tight">
              From Engineering Ideas to Editable 3D Reality.
            </h2>
            <p className="text-xs text-[#718096] leading-relaxed max-w-2xl">
              Generate, validate, edit, and export parametric CAD models using AI-powered engineering. 
              Native OpenCASCADE B-Rep solid synthesis, real microfluidic chamber geometry, and verified AutoCAD DXF/DWG/STEP exports.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => handleSelectPreset('bbb_chip_two_layer')}
              className="px-4 py-2 rounded-xl bg-[#163A75] text-white text-xs font-semibold shadow-card hover:bg-[#0F2852] transition"
            >
              Load Reference BBB Chip
            </button>
            <button
              onClick={() => setShowHeroBanner(false)}
              className="px-3 py-2 rounded-xl bg-white border border-[#DFE5EF] text-xs font-semibold text-[#718096] hover:text-[#163A75] transition"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      {/* 3-Pane Main Workbench */}
      <div className="flex-1 flex overflow-hidden min-h-0">
        {/* Left Pane: AI Copilot & Presets (350px) */}
        {showLeftSidebar && (
          <div className="w-80 lg:w-[350px] shrink-0 h-full border-r border-[#DFE5EF] transition-all">
            <PromptPanel
              prompt={prompt}
              setPrompt={setPrompt}
              onGenerate={handleGenerate}
              isGenerating={isGenerating}
              generationStage={generationStage}
              presets={presets}
              onSelectPreset={handleSelectPreset}
              clarificationQuestions={clarificationQuestions}
              clarificationAnswers={clarificationAnswers}
              onAnswerClarification={(id, val) =>
                setClarificationAnswers((prev) => ({ ...prev, [id]: val }))
              }
              onSubmitClarified={runGeneration}
              aiThought={aiThought}
              referenceImage={referenceImage}
              setReferenceImage={setReferenceImage}
              models={models}
              selectedModel={selectedModel}
              setSelectedModel={setSelectedModel}
              selectedBackend={selectedBackend}
              setSelectedBackend={setSelectedBackend}
            />
          </div>
        )}

        {/* Center Pane: Interactive 3D CAD Viewport ("Show, Don't Tell" Centerpiece) */}
        <div className="flex-1 h-full min-w-0 relative">
          <Viewport3D
            glbBase64={glbBase64}
            glbUrl={glbUrl}
            isCompiling={isCompiling}
            bgTheme={bgTheme}
            onThemeChange={setBgTheme}
          />
        </div>

        {/* Right Pane: Parametric Sliders, Monaco Code Editor, & Engineering Panel (430px) */}
        {showRightSidebar && (
          <div className="w-96 lg:w-[430px] shrink-0 h-full border-l border-[#DFE5EF] flex flex-col bg-white transition-all shadow-subtle">
            {rightTab === 'both' ? (
              <>
                {/* Sliders on top half */}
                <div className="h-1/2 border-b border-[#DFE5EF] overflow-hidden flex flex-col">
                  <ParametricSliders
                    parameters={parameters}
                    onParamChange={handleParamChange}
                    isCompiling={isCompiling}
                  />
                </div>

                {/* Monaco Code on bottom half */}
                <div className="h-1/2 overflow-hidden flex flex-col">
                  <CodeEditorPane
                    code={code}
                    onChange={setCode}
                    onRecompile={handleRecompile}
                    isCompiling={isCompiling}
                    error={error}
                    errorLine={errorLine}
                  />
                </div>
              </>
            ) : rightTab === 'sliders' ? (
              <ParametricSliders
                parameters={parameters}
                onParamChange={handleParamChange}
                isCompiling={isCompiling}
              />
            ) : rightTab === 'code' ? (
              <CodeEditorPane
                code={code}
                onChange={setCode}
                onRecompile={handleRecompile}
                isCompiling={isCompiling}
                error={error}
                errorLine={errorLine}
              />
            ) : (
              <EngineeringPanel
                specification={specification}
                featurePlan={featurePlan}
                featureTree={featureTree}
                validation={validation}
                history={history}
                attempts={attempts}
              />
            )}
          </div>
        )}
      </div>

      {/* Bottom Telemetry & Multi-Format CAD Export Bar */}
      <TelemetryBar
        isValid={Boolean(validation?.is_valid || (metrics.is_watertight && !error))}
        isCompiling={isCompiling}
        attempts={attempts}
        executionMs={executionMs}
        metrics={metrics}
        validation={validation}
        hardware={hardware}
        inferenceBackend={selectedBackend}
        tokensPerSec={tokensPerSec}
        stepUrl={stepUrl}
        stlUrl={stlUrl}
        glbUrl={glbUrl}
        dxf3dUrl={dxf3dUrl}
        dwg3dUrl={dwg3dUrl}
        dwg3dStatus={dwg3dStatus}
        dxf2dUrl={dxf2dUrl}
        dwg2dUrl={dwg2dUrl}
        dwg2dStatus={dwg2dStatus}
        dwgUrl={dwgUrl}
        dxfUrl={dxfUrl}
        pyUrl={pyUrl}
        code={code}
      />
    </div>
  );
};
