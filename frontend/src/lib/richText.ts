import DOMPurify from "dompurify";

const TAGS_PERMITIDAS = ["b", "br", "div", "em", "i", "li", "ol", "p", "strong", "u", "ul"];

export function escapeHtml(value: unknown) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

/** Deixa só formatação simples, sem nenhum atributo. O backend repete a limpeza ao gravar. */
export function sanitizeRichText(value?: string | null) {
  const raw = (value ?? "").trim();
  if (!raw) return "";
  if (!/<\/?[a-z][\s\S]*>/i.test(raw)) return escapeHtml(raw).replace(/\r?\n/g, "<br>");

  return DOMPurify.sanitize(raw, { ALLOWED_TAGS: TAGS_PERMITIDAS, ALLOWED_ATTR: [], ALLOW_DATA_ATTR: false })
    .replace(/<(\/?)b>/g, "<$1strong>")
    .replace(/<(\/?)i>/g, "<$1em>")
    .trim();
}

export function richTextToPlainText(value?: string | null) {
  // Uma quebra entre blocos evita que "fim</p><p>início" vire "fiminício".
  const html = sanitizeRichText(value).replace(/<(br|\/p|\/div|\/li)>/g, "<$1> ");
  const documento = new DOMParser().parseFromString(html, "text/html");
  return (documento.body.textContent ?? "").replace(/\s+/g, " ").trim();
}

export function isRichTextEmpty(value?: string | null) {
  return !richTextToPlainText(value);
}
