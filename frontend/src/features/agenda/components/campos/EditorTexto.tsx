import { ClipboardEvent, useEffect, useId, useRef } from "react";

import { isRichTextEmpty, sanitizeRichText } from "@/lib/richText";

import Botao from "../Botao";
import { CLASSE_ROTULO } from "./CampoFlutuante";

const COMANDOS = [
  { command: "bold", label: "B", title: "Negrito" },
  { command: "italic", label: "I", title: "Itálico" },
  { command: "insertUnorderedList", label: "• Lista", title: "Lista com tópicos" },
  { command: "insertOrderedList", label: "1. Lista", title: "Lista numerada" },
  { command: "removeFormat", label: "Limpar", title: "Limpar formatação" },
];

type EditorTextoProps = {
  rotulo: string;
  value: string;
  placeholder: string;
  required?: boolean;
  onChange: (value: string) => void;
};

export default function EditorTexto({ rotulo, value, placeholder, required, onChange }: EditorTextoProps) {
  const labelId = useId();
  const editorRef = useRef<HTMLDivElement | null>(null);

  // Enquanto o campo está em foco, quem manda é o navegador: reescrever moveria o cursor.
  useEffect(() => {
    const editor = editorRef.current;
    if (!editor || document.activeElement === editor) return;
    const sanitized = sanitizeRichText(value);
    if (editor.innerHTML !== sanitized) editor.innerHTML = sanitized;
  }, [value]);

  function sincronizar() {
    if (editorRef.current) onChange(sanitizeRichText(editorRef.current.innerHTML));
  }

  function executar(command: string) {
    editorRef.current?.focus();
    // Obsoleto, mas ainda é a única API nativa de formatação em contentEditable.
    document.execCommand(command, false);
    sincronizar();
  }

  /** O HTML copiado de fora é limpo antes de entrar na página. */
  function colar(event: ClipboardEvent) {
    event.preventDefault();
    const { clipboardData } = event;
    const conteudo = clipboardData.getData("text/html") || clipboardData.getData("text/plain");
    document.execCommand("insertHTML", false, sanitizeRichText(conteudo));
    sincronizar();
  }

  return (
    <div className="grid gap-1">
      <span id={labelId} className={CLASSE_ROTULO}>
        {rotulo}
        {required ? <span className="ml-1 text-primary">*</span> : null}
      </span>
      <div className="rounded-xl border border-border bg-input focus-within:border-primary">
        <div className="flex flex-wrap gap-1 border-b border-border p-2" role="toolbar" aria-label={`Formatação de ${rotulo}`}>
          {COMANDOS.map((item) => (
            <Botao
              key={item.command}
              pequeno
              title={item.title}
              aria-label={item.title}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => executar(item.command)}
            >
              {item.label}
            </Botao>
          ))}
        </div>
        <div className="relative">
          {isRichTextEmpty(value) ? (
            <span className="pointer-events-none absolute left-3 top-2 text-sm text-muted-foreground" aria-hidden="true">
              {placeholder}
            </span>
          ) : null}
          <div
            ref={editorRef}
            role="textbox"
            aria-multiline="true"
            aria-labelledby={labelId}
            aria-required={required}
            contentEditable
            suppressContentEditableWarning
            onInput={sincronizar}
            onBlur={sincronizar}
            onPaste={colar}
            className="rich-text-content min-h-28 rounded-b-xl px-3 py-2 text-sm text-foreground"
          />
        </div>
      </div>
    </div>
  );
}
