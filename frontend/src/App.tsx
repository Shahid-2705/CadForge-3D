import React, { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { Box, CircleAlert, CodeXml, PanelLeftClose, ScanLine, SlidersHorizontal, Sparkles, X } from 'lucide-react';
import { cadApi } from './api/cadApi';
import { PromptPanel, modelId } from './components/PromptPanel';
import { Viewport3D } from './components/Viewport3D';
import { ParametricSliders } from './components/ParametricSliders';
import { EngineeringPanel } from './components/EngineeringPanel';
import { ExportMenu, TelemetryBar } from './components/TelemetryBar';
import { ClarifyQuestion, CompileResult, GenerateResult, ModelInfo, PresetModel } from './types/cad';
import impellerCode from './examples/impeller.py?raw';
import impellerData from './examples/impeller.json';

const CodeEditorPane = lazy(() =>
  import('./components/CodeEditorPane').then(({ CodeEditorPane }) => ({ default: CodeEditorPane }))
);
const starter: CompileResult = { ...impellerData, code: impellerCode };
const impeller = {
  title: 'Centrifugal impeller', category: 'Fluid mechanics', code: impellerCode,
  description: 'Backward-swept impeller with a stepped hub',
  prompt: 'Design a 120 mm centrifugal impeller with 12 swept blades, a 16 mm center bore and a total height of 38 mm.',
};
const modes = { Design: Box, Code: CodeXml, Inspect: ScanLine };
type Mode = keyof typeof modes;

export const App: React.FC = () => {
  const [prompt, setPrompt] = useState(impeller.prompt);
  const [code, setCode] = useState(impellerCode);
  const [result, setResult] = useState(starter);
  const [generation, setGeneration] = useState<GenerateResult>();
  const [designTitle, setDesignTitle] = useState(impeller.title);
  const [designRevision, setDesignRevision] = useState(0);
  const [stage, setStage] = useState('');
  const [error, setError] = useState('');
  const [errorLine, setErrorLine] = useState<number>();
  const [presets, setPresets] = useState<Record<string, PresetModel>>({ impeller });
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [modelKey, setModelKey] = useState('ollama/qwen2.5:7b-instruct');
  const [connection, setConnection] = useState<'connecting' | 'online' | 'offline'>('connecting');
  const [questions, setQuestions] = useState<ClarifyQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, string | number>>({});
  const [showPanel, setShowPanel] = useState(() => window.innerWidth >= 760);
  const [mode, setMode] = useState<Mode>('Design');
  const [parametersOpen, setParametersOpen] = useState(false);
  const working = useRef(false);

  useEffect(() => {
    let active = true;
    let modelRequestPending = false;
    const refreshModels = async () => {
      if (document.hidden || modelRequestPending) return;
      modelRequestPending = true;
      try {
        const data = (await cadApi.getModels()).filter((model) => model.is_online);
        if (active) {
          setModels(data);
          setConnection('online');
          setModelKey((current) => data.some((model) => modelId(model) === current) ? current : '');
        }
      } catch {
        if (active) setConnection('offline');
      } finally {
        modelRequestPending = false;
      }
    };
    refreshModels();
    const timer = window.setInterval(refreshModels, 15000);
    document.addEventListener('visibilitychange', refreshModels);
    return () => {
      active = false;
      clearInterval(timer);
      document.removeEventListener('visibilitychange', refreshModels);
    };
  }, []);

  useEffect(() => {
    if (connection !== 'online') return;
    let active = true;
    cadApi.getPresets().then((data) => {
        if (active) setPresets({ impeller, ...data });
    }).catch(() => {});
    return () => { active = false; };
  }, [connection]);

  const changePrompt = (value: string) => {
    setPrompt(value);
    setQuestions([]);
    setAnswers({});
  };

  const run = async (label: string, work: () => Promise<void>) => {
    if (working.current) return;
    working.current = true;
    setStage(label);
    setError('');
    setErrorLine(undefined);
    try {
      await work();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'The workspace request failed.');
    } finally {
      working.current = false;
      setStage('');
    }
  };

  const acceptResult = (next: CompileResult) => {
    if (!next.success) {
      setError(next.traceback || next.error_type || 'OpenCASCADE could not build this solid.');
      setErrorLine(next.line_number);
      return false;
    }
    setResult(next);
    setCode(next.code);
    return true;
  };

  const loadPreset = (key: string) => {
    const preset = presets[key];
    if (!preset) return;
    void run('Building example', async () => {
      if (!acceptResult(key === 'impeller' ? starter : await cadApi.compile(preset.code))) return;
      setDesignTitle(preset.title);
      changePrompt(preset.prompt);
      setGeneration(undefined);
      setDesignRevision((revision) => revision + 1);
      if (window.innerWidth < 760) setShowPanel(false);
    });
  };

  const generate = async (confirmedAnswers?: Record<string, string | number>) => {
    setQuestions([]);
    setAnswers({});
    setStage('Generating solid');
    const model = models.find((item) => modelId(item) === modelKey);
    const response = await cadApi.generate(prompt.trim(), true, confirmedAnswers, undefined, model?.backend, model?.name);
    if (!acceptResult(response)) return;
    setGeneration(response);
    setDesignTitle(response.specification?.part_name || 'Generated design');
    setDesignRevision((revision) => revision + 1);
    if (window.innerWidth < 760) setShowPanel(false);
  };

  const handleGenerate = (audit: boolean) => {
    if (!prompt.trim()) return;
    void run(audit ? 'Checking dimensions' : 'Generating solid', async () => {
      if (audit) {
        const clarification = await cadApi.clarify(prompt.trim());
        if (clarification.needs_clarification && clarification.questions.length) {
          setQuestions(clarification.questions);
          setAnswers(Object.fromEntries(clarification.questions.map((question) => [question.id, question.default_value])));
          return;
        }
      }
      await generate();
    });
  };

  const compile = (overrides?: Record<string, number>) => {
    if (!code.trim()) return;
    void run(overrides ? 'Applying dimensions' : 'Running CadQuery', async () => {
      if (acceptResult(await cadApi.compile(code, overrides)) && window.innerWidth < 760) setShowPanel(false);
    });
  };

  const busy = Boolean(stage);
  const openMode = (next: Mode) => {
    setMode(next);
    setShowPanel(true);
  };

  const editParameter = (name: string) => {
    openMode('Design');
    setParametersOpen(true);
    requestAnimationFrame(() => document.getElementById(`parameter-${name}`)?.focus());
  };

  const exportStarter = (format: keyof CompileResult) => {
    void run('Preparing export', async () => {
      const compiled = await cadApi.compile(starter.code);
      if (!compiled.success) {
        setError(compiled.traceback || 'Could not prepare this file.');
        return;
      }
      setResult(compiled);
      const path = compiled[format];
      if (typeof path !== 'string') {
        setError('The requested format is unavailable for this model.');
        return;
      }
      const link = document.createElement('a');
      link.href = cadApi.getDownloadUrl(path);
      link.download = '';
      link.click();
    });
  };

  return (
    <div className="studio-shell">
      <header className="studio-header">
        <div className="studio-brand">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          CadForge
        </div>
        <nav className="studio-modes" aria-label="Workspace">
          {(Object.keys(modes) as Mode[]).map((name) => {
            const Icon = modes[name];
            return <button key={name} aria-pressed={mode === name} onClick={() => openMode(name)}>
              <Icon size={17} />{name}
            </button>;
          })}
        </nav>
        <div className="studio-actions">
          <span className="studio-connection" role="status">
            <i data-state={connection} /> {connection === 'online' ? 'Kernel online' : connection === 'offline' ? 'Disconnected' : 'Connecting'}
          </span>
          <ExportMenu result={result} prepare={result === starter ? exportStarter : undefined} busy={busy} />
        </div>
      </header>

      <main className="studio-workbench" data-mode={mode} data-panel={showPanel}>
        <aside className="studio-panel" hidden={!showPanel} aria-label="Workspace panel">
          <div className="panel-head">
            {mode === 'Design' ? (
              <div className="panel-tabs">
                <button aria-pressed={!parametersOpen} onClick={() => setParametersOpen(false)}><Sparkles size={16} />Create</button>
                <button aria-pressed={parametersOpen} onClick={() => setParametersOpen(true)}><SlidersHorizontal size={16} />Parameters</button>
              </div>
            ) : <h2>{mode === 'Code' ? 'CadQuery editor' : 'Model inspector'}</h2>}
            <button className="icon" title="Collapse panel" aria-label="Collapse panel" onClick={() => setShowPanel(false)}><PanelLeftClose size={18} /></button>
          </div>
          <div className="panel-body" hidden={mode !== 'Design' || parametersOpen}>
            <PromptPanel
              prompt={prompt} setPrompt={changePrompt}
              onGenerate={handleGenerate} busy={busy} generationStage={stage}
              presets={presets} onSelectPreset={loadPreset}
              clarificationQuestions={questions} clarificationAnswers={answers}
              onAnswerClarification={(id, value) => setAnswers((previous) => ({ ...previous, [id]: value }))}
              onSubmitClarified={() => void run('Generating solid', () => generate(answers))}
              models={models} modelKey={modelKey} setModelKey={setModelKey}
            />
          </div>
          <div className="panel-body" hidden={mode !== 'Design' || !parametersOpen}>
            <ParametricSliders key={designRevision} parameters={result.parameters} onParamChange={compile} isCompiling={busy} />
          </div>
          {mode === 'Code' && (
            <div className="panel-body editor">
              <Suspense fallback={<p className="p-4 text-sm">Loading editor…</p>}>
                <CodeEditorPane code={code} onChange={setCode} onRecompile={() => compile()} isCompiling={busy} error={error} errorLine={errorLine} />
              </Suspense>
            </div>
          )}
          {mode === 'Inspect' && (
            <div className="panel-body inspection">
              <EngineeringPanel specification={generation?.specification} featurePlan={generation?.feature_plan}
                featureTree={result.feature_tree ?? []} validation={result.validation}
                history={generation?.history ?? []} attempts={generation?.attempts ?? 1} />
            </div>
          )}
        </aside>
        <section className="studio-view" aria-label="3D workspace">
          <Viewport3D
            source={result.code === impellerCode ? '/impeller.glb' : result.glb_url ? cadApi.getDownloadUrl(result.glb_url) : result.glb_base64}
            busyLabel={stage}
            onEdit={editParameter}
            onExpand={showPanel ? undefined : () => setShowPanel(true)}
          />
          <TelemetryBar title={designTitle} result={result} generation={generation} />
        </section>
        {error && (
          <div className="studio-error" role="alert">
            <CircleAlert size={17} />
            <details><summary>{error.split('\n')[0].slice(0, 150)}</summary><pre>{error}</pre></details>
            <button aria-label="Dismiss error" onClick={() => setError('')}><X size={16} /></button>
          </div>
        )}
      </main>
    </div>
  );
};
