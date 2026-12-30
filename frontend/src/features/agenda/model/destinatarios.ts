const MAX_DESTINATARIOS = 20;

export function parseDestinatarios(value: string): { emails: string[]; error: string } {
  const emails = [...new Set(value.toLowerCase().split(/[,;\s]+/).filter(Boolean))];
  const invalido = emails.find((email) => !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email));
  if (invalido) return { emails: [], error: `E-mail inválido: ${invalido}` };
  if (emails.length > MAX_DESTINATARIOS) {
    return { emails: [], error: `Informe no máximo ${MAX_DESTINATARIOS} destinatários.` };
  }
  return { emails, error: "" };
}
