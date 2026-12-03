import { renderMessage } from "@/lib/renderMessage";

describe("renderMessage", () => {
  it("renders paragraphs, lists and emphasis", () => {
    const html = renderMessage("Hello **there**\n\n- one\n- two");
    expect(html).toBe("<p>Hello <strong>there</strong></p><ul><li>one</li><li>two</li></ul>");
  });

  it("renders links and images", () => {
    expect(renderMessage("[Acme](https://acme.example)")).toContain('<a href="https://acme.example"');
    expect(renderMessage("![logo](https://cdn.acme.example/l.png)")).toContain('<img alt="logo" src="https://cdn.acme.example/l.png">');
  });

  it("keeps fenced code blocks", () => {
    expect(renderMessage("```\nx = 1\n```")).toBe("<pre><code>x = 1\n</code></pre>");
  });
});
