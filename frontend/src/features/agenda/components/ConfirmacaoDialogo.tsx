import { ReactNode, useState } from "react";

import Botao from "./Botao";
import Dialogo from "./Dialogo";

type ConfirmacaoDialogoProps = {
  sobretitulo: string;
  titulo: string;
  confirmar: string;
  cancelar?: string;
  perigo?: boolean;
  onConfirm: () => unknown;
  onClose: () => void;
  children: ReactNode;
};

export default function ConfirmacaoDialogo({
  sobretitulo,
  titulo,
  confirmar,
  cancelar = "Cancelar",
  perigo,
  onConfirm,
  onClose,
  children,
}: ConfirmacaoDialogoProps) {
  const [ocupado, setOcupado] = useState(false);

  async function handleConfirm() {
    setOcupado(true);
    await onConfirm();
    setOcupado(false);
  }

  return (
    <Dialogo
      sobretitulo={sobretitulo}
      titulo={titulo}
      onClose={onClose}
      rodape={
        <>
          <Botao onClick={onClose}>{cancelar}</Botao>
          <Botao variante={perigo ? "perigo" : "primario"} disabled={ocupado} onClick={() => void handleConfirm()}>
            {confirmar}
          </Botao>
        </>
      }
    >
      <div className="text-sm leading-6 text-muted-foreground">{children}</div>
    </Dialogo>
  );
}
