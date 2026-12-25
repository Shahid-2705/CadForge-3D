/// <reference types="vite/client" />
import React from 'react';
import Editor, { loader, OnMount } from '@monaco-editor/react';
import * as monaco from 'monaco-editor/editor/editor.api.js';
import EditorWorker from 'monaco-editor/editor/editor.worker.js?worker';
import 'monaco-editor/languages/definitions/python/register.js';
import { Play, Copy, Check, Terminal, AlertCircle } from 'lucide-react';

Object.assign(globalThis, { MonacoEnvironment: { getWorker: () => new EditorWorker() } });
loader.config({ monaco });

interface CodeEditorPaneProps {
  code: string;
  onChange: (val: string) => void;
  onRecompile: () => void;
  isCompiling: boolean;
  error?: string;
  errorLine?: number;
}

export const CodeEditorPane: React.FC<CodeEditorPaneProps> = ({
  code,
  onChange,
  onRecompile,
  isCompiling,
  error,
  errorLine,
}) => {
  const [copied, setCopied] = React.useState(false);

  const handleEditorDidMount: OnMount = (editor) => {
    const provider = monaco.languages.registerCompletionItemProvider('python', {
      provideCompletionItems: (model, position) => {
        const word = model.getWordUntilPosition(position);
        const range = new monaco.Range(position.lineNumber, word.startColumn, position.lineNumber, word.endColumn);
        const suggestions = [
          {
            label: 'cq.Workplane("XY")',
            kind: monaco.languages.CompletionItemKind.Snippet,
            insertText: 'cq.Workplane("XY")',
            documentation: 'Initialize CadQuery workplane on XY plane',
          },
          {
            label: 'box(length, width, height)',
            kind: monaco.languages.CompletionItemKind.Method,
            insertText: 'box(${1:10}, ${2:10}, ${3:10})',
            insertTextRules: monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet,
            documentation: 'Create a 3D box solid',
          },
          {
            label: 'slot2D(length, width)',
            kind: monaco.languages.CompletionItemKind.Method,
            insertText: 'slot2D(${1:10.0}, ${2:4.0})',
            insertTextRules: monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet,
            documentation: 'Create a 2D stadium/slot profile with semicircular ends',
          },
          {
            label: 'circle(radius).cutThruAll()',
            kind: monaco.languages.CompletionItemKind.Method,
            insertText: 'circle(${1:radius}).cutThruAll()',
            insertTextRules: monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet,
            documentation: 'Cut through-hole hole',
          },
          {
            label: 'edges().fillet(radius)',
            kind: monaco.languages.CompletionItemKind.Method,
            insertText: 'edges("${1:>Z}").fillet(${2:1.0})',
            insertTextRules: monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet,
            documentation: 'Apply fillets to filtered edges',
          },
        ];
        return { suggestions: suggestions.map((suggestion) => ({ ...suggestion, range })) };
      },
    });
    editor.onDidDispose(() => provider.dispose());
  };

  const copyCode = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex flex-col h-full bg-white text-[#263750] border-t border-[#DFE5EF]">
      {/* Editor Toolbar */}
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-[#DFE5EF] bg-[#F7F8FC]/80">
        <div className="flex items-center gap-2">
          <Terminal className="w-4 h-4 text-[#356AE6]" />
          <span className="text-xs font-mono font-bold text-[#163A75]">
            script.py
          </span>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={copyCode}
            className="flex items-center gap-1 px-2.5 py-1 text-xs font-semibold text-[#718096] hover:text-[#163A75] hover:bg-[#EAF1FF] rounded-lg transition"
            title="Copy CadQuery Python Code"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-[#20A69A]" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{copied ? 'Copied' : 'Copy'}</span>
          </button>

          <button
            onClick={onRecompile}
            disabled={isCompiling || !code.trim()}
            className="flex items-center gap-1.5 px-3 py-1 text-xs font-semibold rounded-xl bg-[#356AE6] hover:bg-[#2B58C4] disabled:opacity-50 text-white shadow-subtle transition cursor-pointer"
          >
            <Play className={`w-3.5 h-3.5 fill-current ${isCompiling ? 'animate-spin' : ''}`} />
            <span>{isCompiling ? 'Compiling...' : 'Run Code'}</span>
          </button>
        </div>
      </div>

      {/* Monaco Light Editor */}
      <div className="flex-1 w-full min-h-0 bg-white">
        <Editor
          height="100%"
          language="python"
          theme="vs"
          value={code}
          onChange={(val) => onChange(val || '')}
          onMount={handleEditorDidMount}
          options={{
            fontSize: 12,
            fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            automaticLayout: true,
            tabSize: 4,
            lineNumbers: 'on',
            lineDecorationsWidth: 6,
            renderLineHighlight: 'all',
            readOnly: isCompiling,
          }}
        />
      </div>

      {/* Error Traceback Alert Drawer */}
      {error && (
        <div className="max-h-40 overflow-y-auto border-t border-red-300 bg-red-50/80 p-3 text-xs font-mono text-red-900 select-text">
          <div className="flex items-center gap-1.5 font-bold text-red-700 mb-1">
            <AlertCircle className="w-4 h-4 shrink-0 text-red-600" />
            <span>OpenCASCADE Kernel Error {errorLine ? `(Line ${errorLine})` : ''}</span>
          </div>
          <pre className="whitespace-pre-wrap text-[11px] text-red-800 leading-relaxed font-mono">
            {error}
          </pre>
        </div>
      )}
    </div>
  );
};
