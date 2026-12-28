import { describe, expect, it } from "vitest";

import { escapeHtml, isRichTextEmpty, richTextToPlainText, sanitizeRichText } from "./richText";

describe("sanitizeRichText", () => {
  it("remove script, eventos e tags fora da lista", () => {
    const sujo = '<p onclick="roubar()">Oi <img src=x onerror="roubar()"><script>roubar()</script><a href="javascript:x">link</a></p>';
    expect(sanitizeRichText(sujo)).toBe("<p>Oi link</p>");
  });

  it("remove atributos e padroniza negrito e itálico", () => {
    expect(sanitizeRichText('<b style="color:red" data-x="1">A</b> <i class="y">B</i>')).toBe(
      "<strong>A</strong> <em>B</em>",
    );
  });

  it("preserva listas e quebras", () => {
    const html = "<ul><li>um</li><li>dois</li></ul><br>";
    expect(sanitizeRichText(html)).toBe(html);
  });

  it("escapa texto puro e converte quebras de linha", () => {
    expect(sanitizeRichText("5 < 6 & 7\nfim")).toBe("5 &lt; 6 &amp; 7<br>fim");
  });
});

describe("texto puro", () => {
  it("separa blocos ao converter", () => {
    expect(richTextToPlainText("<p>fim</p><p>começo</p>")).toBe("fim começo");
  });

  it("trata marcação sem conteúdo como vazio", () => {
    expect(isRichTextEmpty("<div><br></div>&nbsp;")).toBe(true);
    expect(isRichTextEmpty(null)).toBe(true);
    expect(isRichTextEmpty("<p>a</p>")).toBe(false);
  });

  it("escapa aspas para uso em atributos", () => {
    expect(escapeHtml(`<a b="c" d='e'>`)).toBe("&lt;a b=&quot;c&quot; d=&#039;e&#039;&gt;");
  });
});
