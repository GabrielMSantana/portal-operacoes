const MAX_ANEXOS = 5;
const MAX_TAMANHO = 10 * 1024 * 1024;

export function juntarAnexos(atuais: File[], novos: File[]) {
  const validos = novos.filter((file) => file.size <= MAX_TAMANHO);
  const todos = [...atuais, ...validos];
  const avisos = [
    validos.length < novos.length && "Cada anexo complementar deve ter no máximo 10 MB.",
    todos.length > MAX_ANEXOS && `Envie no máximo ${MAX_ANEXOS} anexos complementares.`,
  ];
  return { anexos: todos.slice(0, MAX_ANEXOS), aviso: avisos.filter(Boolean).join(" ") };
}
