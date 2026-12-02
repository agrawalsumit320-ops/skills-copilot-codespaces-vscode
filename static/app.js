const form = document.querySelector("#chat-form");
const input = document.querySelector("#message-input");
const messages = document.querySelector("#messages");
const sendButton = document.querySelector("#send-button");

function escapeHtml(text) {
  return text.replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

function safeLink(url) {
  try {
    const parsed = new URL(url, window.location.origin);
    return ["http:", "https:", "mailto:"].includes(parsed.protocol) ? escapeHtml(url) : null;
  } catch {
    return null;
  }
}

function renderInline(text) {
  const tokens = [];
  const escaped = escapeHtml(text).replace(/`([^`]+)`|\[([^\]]+)\]\(([^)\s]+)\)/g, (match, code, label, url) => {
    if (code !== undefined) {
      tokens.push(`<code>${code}</code>`);
    } else {
      const href = safeLink(url);
      tokens.push(href ? `<a href="${href}" target="_blank" rel="noopener noreferrer">${label}</a>` : match);
    }
    return `\u0000${tokens.length - 1}\u0000`;
  });
  return escaped
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(/\u0000(\d+)\u0000/g, (_, index) => tokens[Number(index)]);
}

function renderMarkdown(markdown) {
  const lines = markdown.split(/\r?\n/);
  const blocks = [];
  let paragraph = [];
  let list = [];
  let code = null;
  const flushParagraph = () => {
    if (paragraph.length) {
      blocks.push(`<p>${paragraph.map(renderInline).join("<br>")}</p>`);
      paragraph = [];
    }
  };
  const flushList = () => {
    if (list.length) {
      const tag = list[0].ordered ? "ol" : "ul";
      blocks.push(`<${tag}>${list.map((item) => `<li>${renderInline(item.text)}</li>`).join("")}</${tag}>`);
      list = [];
    }
  };

  for (const line of lines) {
    if (line.trimStart().startsWith("```")) {
      flushParagraph();
      flushList();
      if (code !== null) {
        blocks.push(`<pre><code>${escapeHtml(code.join("\n"))}</code></pre>`);
        code = null;
      } else {
        code = [];
      }
    } else if (code !== null) {
      code.push(line);
    } else if (!line.trim()) {
      flushParagraph();
      flushList();
    } else if (/^#{1,3}\s/.test(line)) {
      flushParagraph();
      flushList();
      const heading = line.match(/^(#{1,3})\s+(.*)$/);
      const level = heading[1].length;
      blocks.push(`<h${level}>${renderInline(heading[2])}</h${level}>`);
    } else if (/^\s*([-*]|\d+\.)\s+/.test(line)) {
      flushParagraph();
      const item = line.match(/^\s*(?:(\d+)\.|[-*])\s+(.*)$/);
      const ordered = item[1] !== undefined;
      if (list.length && list[0].ordered !== ordered) flushList();
      list.push({ ordered, text: item[2] });
    } else {
      flushList();
      paragraph.push(line);
    }
  }
  if (code !== null) blocks.push(`<pre><code>${escapeHtml(code.join("\n"))}</code></pre>`);
  flushParagraph();
  flushList();
  return blocks.join("");
}

function addMessage(text, role, markdown = false) {
  const article = document.createElement("article");
  article.className = `message ${role}`;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  if (markdown) bubble.innerHTML = renderMarkdown(text);
  else bubble.textContent = text;
  article.append(bubble);
  messages.append(article);
  messages.scrollTop = messages.scrollHeight;
  return article;
}

function showTyping() {
  const indicator = document.createElement("article");
  indicator.className = "message assistant typing";
  indicator.setAttribute("aria-label", "Assistant is typing");
  indicator.innerHTML = '<div class="bubble"><i></i><i></i><i></i></div>';
  messages.append(indicator);
  messages.scrollTop = messages.scrollHeight;
  return indicator;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;

  addMessage(message, "user");
  input.value = "";
  input.style.height = "auto";
  sendButton.disabled = true;
  const typing = showTyping();

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Something went wrong. Please try again.");
    addMessage(data.reply, "assistant", true);
  } catch (error) {
    addMessage(error.message || "Unable to connect. Please try again.", "assistant");
  } finally {
    typing.remove();
    sendButton.disabled = false;
    input.focus();
  }
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 140)}px`;
});
