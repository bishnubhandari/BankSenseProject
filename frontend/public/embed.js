(function() {
  // Create styles
  const style = document.createElement('style');
  style.textContent = `
    .banksense-widget-container {
      position: fixed;
      bottom: 24px;
      right: 24px;
      z-index: 2147483647; /* Max z-index */
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 16px;
    }
    
    .banksense-toggle-btn {
      width: 64px;
      height: 64px;
      border-radius: 32px;
      background: linear-gradient(135deg, #2563eb, #1d4ed8);
      box-shadow: 0 8px 32px rgba(37, 99, 235, 0.4);
      border: 1px solid rgba(255, 255, 255, 0.1);
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      transform-origin: center;
    }
    
    .banksense-toggle-btn:hover {
      transform: scale(1.1);
      box-shadow: 0 12px 40px rgba(37, 99, 235, 0.5);
    }
    
    .banksense-toggle-btn:active {
      transform: scale(0.95);
    }
    
    .banksense-chat-window {
      width: 400px;
      height: 600px;
      max-height: min(700px, calc(100vh - 120px));
      max-width: calc(100vw - 48px);
      background: #0f172a; /* Slate 900 */
      border-radius: 20px;
      box-shadow: 0 24px 60px -12px rgba(0, 0, 0, 0.5);
      border: 1px solid rgba(255, 255, 255, 0.1);
      overflow: hidden;
      opacity: 0;
      transform: translateY(20px) scale(0.95);
      transform-origin: bottom right;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      pointer-events: none;
      display: flex;
      flex-direction: column;
    }
    
    .banksense-chat-window.open {
      opacity: 1;
      transform: translateY(0) scale(1);
      pointer-events: all;
    }
    
    .banksense-iframe {
      width: 100%;
      height: 100%;
      border: none;
      background: transparent;
    }

    /* Pulse animation for attention */
    @keyframes pulse-ring {
      0% { transform: scale(0.5); opacity: 0; }
      50% { opacity: 0.3; }
      100% { transform: scale(1.6); opacity: 0; }
    }
    
    .banksense-pulse {
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      border-radius: 50%;
      border: 2px solid #3b82f6;
      animation: pulse-ring 2s infinite;
      z-index: -1;
    }
  `;
  document.head.appendChild(style);

  // Create container
  const container = document.createElement('div');
  container.className = 'banksense-widget-container';
  
  // Create chat window
  const chatWindow = document.createElement('div');
  chatWindow.className = 'banksense-chat-window';
  
  // Get config from script tag
  const scriptTag = document.currentScript;
  const bankId = scriptTag.getAttribute('data-bank-id') || 'nic-asia';
  const baseUrl = scriptTag.getAttribute('data-base-url') || 'http://localhost:3000';
  
  const iframe = document.createElement('iframe');
  iframe.className = 'banksense-iframe';
  iframe.src = `${baseUrl}/chat/embed/${bankId}`;
  chatWindow.appendChild(iframe);
  
  // Create toggle button
  const btn = document.createElement('button');
  btn.className = 'banksense-toggle-btn';
  
  // Create interior of button
  const updateButtonState = (isOpen) => {
    if (isOpen) {
      btn.innerHTML = `
        <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <line x1="18" y1="6" x2="6" y2="18"></line>
          <line x1="6" y1="6" x2="18" y2="18"></line>
        </svg>
      `;
      // Remove pulse when opened
      const pulse = btn.querySelector('.banksense-pulse');
      if (pulse) pulse.remove();
    } else {
      btn.innerHTML = `
        <div class="banksense-pulse"></div>
        <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
        </svg>
      `;
    }
  };
  
  // Initial state
  updateButtonState(false);
  
  btn.onclick = () => {
    const isOpen = chatWindow.classList.toggle('open');
    updateButtonState(isOpen);
  };
  
  container.appendChild(chatWindow);
  container.appendChild(btn);
  document.body.appendChild(container);
})();
