// Mount the same small launcher on every page. Fetch the chat code on first use.
(() => {
  const source = document.currentScript?.dataset.chat;
  if (!source || document.querySelector('#lb-chat-entry, #mta-root')) return;
  const launcher = document.createElement('div');
  launcher.id = 'lb-chat-entry';
  const button = document.createElement('button');
  button.type = 'button';
  button.id = 'lb-chat-action';
  button.setAttribute('aria-label', 'Mở chat cùng Motoopen');
  button.setAttribute('aria-haspopup', 'dialog');
  const status = document.createElement('div');
  status.setAttribute('role', 'status');
  launcher.append(button, status);
  document.body.append(launcher);

  button.addEventListener('click', () => {
    if (button.disabled) return;
    const script = document.createElement('script');
    button.disabled = true;
    button.setAttribute('aria-busy', 'true');
    status.textContent = '';
    function retry() {
      button.disabled = false;
      button.removeAttribute('aria-busy');
      status.textContent = 'Chưa mở được chat. Bấm để thử lại hoặc chọn Zalo.';
      script.remove();
    }
    script.onerror = retry;
    script.onload = () => {
      if (!window.MotoAI_v38?.open || !document.getElementById('mta-card')) return retry();
      launcher.remove();
      window.MotoAI_v38.open();
    };
    script.src = source;
    document.head.append(script);
  });
})();
