import { useEffect, useRef, useState } from 'react';
import { ArrowRight, Box, Check, ChevronDown, Cpu, Paperclip, Sparkles, X } from 'lucide-react';
import { cadApi } from '../api/cadApi';
import { ClarifyQuestion, ModelInfo, PresetModel } from '../types/cad';

export const modelId = (model: ModelInfo) => `${model.backend}/${model.name}`;

const examples: Record<string, string> = {
  impeller: 'Impeller', spur_gear: 'Spur gear', bearing_housing: 'Bearing housing',
  nema17_mount: 'Motor mount', heatsink: 'Heat sink', l_bracket: 'L-bracket',
};

interface PromptPanelProps {
  prompt: string;
  setPrompt: (prompt: string) => void;
  onGenerate: (audit: boolean) => void;
  busy: boolean;
  generationStage: string;
  presets: Record<string, PresetModel>;
  onSelectPreset: (key: string) => void;
  clarificationQuestions: ClarifyQuestion[];
  clarificationAnswers: Record<string, string | number>;
  onAnswerClarification: (id: string, value: string) => void;
  onSubmitClarified: () => void;
  models: ModelInfo[];
  modelKey: string;
  setModelKey: (key: string) => void;
}

export function PromptPanel({
  prompt, setPrompt, onGenerate, busy, generationStage, presets, onSelectPreset,
  clarificationQuestions, clarificationAnswers, onAnswerClarification, onSubmitClarified,
  models, modelKey, setModelKey,
}: PromptPanelProps) {
  const [audit, setAudit] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const selected = models.find((model) => modelId(model) === modelKey);
  const disabled = busy || uploading;
  const [showAll, setShowAll] = useState(false);
  const questions = useRef<HTMLElement>(null);
  useEffect(() => {
    if (clarificationQuestions.length) questions.current?.scrollIntoView({ block: 'nearest' });
  }, [clarificationQuestions]);

  const uploadSketch = async (file: File) => {
    setUploading(true);
    setUploadError('');
    try {
      const analysis = await cadApi.uploadSketch(file);
      const dimensions = Object.entries(analysis.explicit_dimensions).map(([name, value]) => `${name}: ${value}`);
      setPrompt(`Design ${analysis.detected_object}${dimensions.length ? ` with dimensions ${dimensions.join(', ')}` : ''}.`);
    } catch (failure) {
      setUploadError(failure instanceof Error ? failure.message : 'Sketch analysis failed.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="compose-scroll">
      {!showAll && <>
        <form onSubmit={(event) => { event.preventDefault(); onGenerate(audit); }}>
          <label className="studio-label" htmlFor="design-brief">Design prompt</label>
          <div className="prompt-box">
            <textarea id="design-brief" value={prompt} onChange={(event) => setPrompt(event.target.value)}
              disabled={disabled} placeholder="Describe your part and its dimensions…"
              onKeyDown={(event) => {
                if ((event.ctrlKey || event.metaKey) && event.key === 'Enter' && !disabled && prompt.trim()) {
                  event.preventDefault();
                  onGenerate(audit);
                }
              }} />
            <div className="prompt-tools">
              <label className="studio-upload">
                <Paperclip size={14} />{uploading ? 'Analyzing…' : 'Attach sketch'}
                <input aria-label="Upload reference sketch" type="file" accept="image/*,.pdf" disabled={disabled}
                  onChange={(event) => {
                    const file = event.currentTarget.files?.[0];
                    event.currentTarget.value = '';
                    if (file) void uploadSketch(file);
                  }} />
              </label>
              {prompt && <button className="icon" type="button" title="Clear prompt" aria-label="Clear prompt" disabled={disabled}
                onClick={() => { setPrompt(''); document.getElementById('design-brief')?.focus(); }}><X size={15} /></button>}
            </div>
          </div>
          {uploadError && <p role="alert" className="compose-upload-error">{uploadError}</p>}
          <label className="studio-label" htmlFor="inference-engine">Inference model</label>
          <div className="studio-engine" title={selected?.description}>
            <Cpu size={17} />
            <select id="inference-engine" value={modelKey} disabled={disabled} onChange={(event) => setModelKey(event.target.value)}>
              <option value="">Automatic</option>
              {models.map((model) => (
                <option key={modelId(model)} value={modelId(model)}>
                  {model.backend === 'offline' ? 'Offline geometry engine' : model.name}
                </option>
              ))}
            </select>
            {selected && <span>{selected.description.includes('CPU') ? 'CPU' : selected.backend}</span>}
            <ChevronDown size={15} />
          </div>
          <label className="check-option">
            <input type="checkbox" checked={audit} disabled={disabled} onChange={(event) => setAudit(event.target.checked)} />
            <span><Check size={12} strokeWidth={3}/></span>Check dimensions first
          </label>
          <button className="studio-primary" type="submit" disabled={disabled || !prompt.trim()} title="Generate model (Ctrl or ⌘ + Enter)">
            <Sparkles size={17} />{generationStage || 'Generate model'}<kbd>Ctrl ↵</kbd>
          </button>
        </form>

        {clarificationQuestions.length > 0 && (
          <section className="studio-clarification" ref={questions}>
            <h3>Confirm dimensions</h3>
            {clarificationQuestions.map((question) => (
              <label key={question.id}>
                {question.question}
                <input value={clarificationAnswers[question.id] ?? ''} disabled={busy}
                  list={question.options?.length ? `options-${question.id}` : undefined}
                  onChange={(event) => onAnswerClarification(question.id, event.target.value)} />
                {question.options?.length ? (
                  <datalist id={`options-${question.id}`}>
                    {question.options.map((option) => <option key={option} value={option} />)}
                  </datalist>
                ) : null}
              </label>
            ))}
            <button className="studio-primary" type="button" disabled={busy} onClick={onSubmitClarified}>Build with these dimensions</button>
          </section>
        )}
      </>}

      <section className="studio-library">
        <div className="library-heading">
          <h3>Model library</h3>
          <button onClick={() => setShowAll(!showAll)}>{showAll ? 'Back' : 'View all'}<ArrowRight size={14} /></button>
        </div>
        <div className="examples">
          {Object.entries(presets).slice(0, showAll ? undefined : 4).map(([key, preset]) => (
            <button key={key} type="button" disabled={disabled} title={preset.title} onClick={() => {
              setShowAll(false);
              onSelectPreset(key);
            }}>
              {examples[key] ? <img src={`/${key}.webp`} alt="" /> : <Box size={26} />}
              <span>{examples[key] || preset.title}</span>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
