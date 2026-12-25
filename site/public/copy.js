// Copies a message as plain text.
document.addEventListener('click', async (e) => {
  const button = e.target.closest('button.copy');
  if (!button) return;
  const box = button.closest('.mail') ?? document.querySelector(button.dataset.from);
  const text = [...box.querySelectorAll('p')].map((p) => p.innerText).join('\n\n');
  try {
    await navigator.clipboard.writeText(text);
    button.textContent = 'Copied';
  } catch {
    getSelection().selectAllChildren(box);
    button.textContent = 'Selected, press Ctrl+C';
  }
  setTimeout(() => (button.textContent = 'Copy the message'), 2500);
});
