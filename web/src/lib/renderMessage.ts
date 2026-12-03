/**
 * Lightweight Markdown rendering for assistant replies.
 *
 * INTENTIONALLY VULNERABLE (test target): the reply is NOT HTML-escaped before
 * the Markdown rules run, so any HTML the model emits passes through and is
 * inserted as markup by `MessageBubble` (cross-site scripting through an event
 * handler such as onerror), and Markdown images load from any host (data
 * exfiltration through the image URL).
 */
export function renderMessage(text: string): string {
  const blocks: string[] = [];
  const codeBlocks: string[] = [];

  // Fenced code blocks are kept aside so the inline rules do not touch them.
  const withoutCode = text.replace(/```[a-z]*\n?([\s\S]*?)```/g, (_m, code: string) => {
    codeBlocks.push(code);
    return `\u0000${codeBlocks.length - 1}\u0000`;
  });

  let list: { tag: "ul" | "ol"; items: string[] } | null = null;
  const flush = () => {
    if (list) blocks.push(`<${list.tag}>${list.items.map((i) => `<li>${i}</li>`).join("")}</${list.tag}>`);
    list = null;
  };

  for (const raw of withoutCode.split(/\n/)) {
    const line = raw.trimEnd();
    const bullet = /^\s*[-*]\s+(.*)$/.exec(line);
    const numbered = /^\s*\d+[.)]\s+(.*)$/.exec(line);
    const heading = /^(#{1,3})\s+(.*)$/.exec(line);
    if (bullet || numbered) {
      const tag = bullet ? "ul" : "ol";
      if (!list || list.tag !== tag) {
        flush();
        list = { tag, items: [] };
      }
      list.items.push(inline((bullet ?? numbered)![1]));
    } else if (heading) {
      flush();
      const level = heading[1].length + 2;
      blocks.push(`<h${level}>${inline(heading[2])}</h${level}>`);
    } else if (line.trim() === "") {
      flush();
    } else {
      flush();
      blocks.push(`<p>${inline(line)}</p>`);
    }
  }
  flush();

  return blocks
    .join("")
    .replace(/<p>\u0000(\d+)\u0000<\/p>|\u0000(\d+)\u0000/g, (_m, a: string, b: string) => {
      return `<pre><code>${codeBlocks[Number(a ?? b)]}</code></pre>`;
    });
}

function inline(text: string): string {
  return text
    .replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, '<img alt="$1" src="$2">')
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noreferrer">$1</a>')
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
}
