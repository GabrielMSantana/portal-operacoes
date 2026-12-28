import { ReactNode, useId } from "react";
import { createPortal } from "react-dom";

import { useDialog } from "./useDialog";

type ModalProps = {
  open: boolean;
  title: string;
  eyebrow?: string;
  description?: string;
  /** Conteúdo abaixo do título, como dados do registro. */
  meta?: ReactNode;
  /** Conteúdo ao lado do botão de fechar, como selos de status. */
  badges?: ReactNode;
  onClose: () => void;
  children: ReactNode;
  className?: string;
};

export default function Modal({
  open,
  title,
  eyebrow,
  description,
  meta,
  badges,
  onClose,
  children,
  className,
}: ModalProps) {
  const titleId = useId();
  const dialogRef = useDialog<HTMLDivElement>(open, onClose);

  if (!open) return null;

  // O portal evita que o cabeçalho fixo, com filtro, vire a referência de posição do modal.
  return createPortal(
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div
        ref={dialogRef}
        className={`modal${className ? ` ${className}` : ""}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="modal__header">
          <div>
            {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
            <h2 id={titleId}>{title}</h2>
            {description ? <p className="panel__description">{description}</p> : null}
            {meta}
          </div>
          <div className="modal__header-actions">
            {badges}
            <button className="icon-button" type="button" onClick={onClose} aria-label="Fechar modal">
              ×
            </button>
          </div>
        </div>
        <div className="modal__body">{children}</div>
      </div>
    </div>,
    document.body,
  );
}
