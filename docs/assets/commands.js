// Copy shell continuations as one command, preserving all other code blocks.
document.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-clipboard-target]");
  const block = button?.closest(".language-console.highlight");
  const text = block?.querySelector("pre code")?.textContent.trim();
  if (!text || !/\\\r?\n/.test(text)) return;
  button.dataset.clipboardText = text.replace(/\s*\\\r?\n\s*/g, " ");
}, true);
