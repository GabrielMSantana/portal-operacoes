import { isRichTextEmpty, sanitizeRichText } from "@/lib/richText";

export default function RichTextContent({ value }: { value?: string | null }) {
  if (isRichTextEmpty(value)) return <span>-</span>;
  // Único ponto que injeta HTML na tela; o conteúdo passa sempre pelo DOMPurify.
  return <div className="rich-text-content" dangerouslySetInnerHTML={{ __html: sanitizeRichText(value) }} />;
}
