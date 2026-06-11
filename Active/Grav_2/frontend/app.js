// Initialize Icons
lucide.createIcons();

// DOM Elements
const chatContainer = document.getElementById('chat-container');
const userInput = document.getElementById('user-input');
const btnSend = document.getElementById('btn-send');
const btnOpenContext = document.getElementById('btn-open-context');
const btnViewContextModal = document.getElementById('btn-view-context-modal');
const contextModal = document.getElementById('context-modal');
const btnCloseModal = document.getElementById('btn-close-modal');
const modalBackdrop = document.getElementById('modal-backdrop');
const modalPanel = document.getElementById('modal-panel');
const contextEditor = document.getElementById('context-editor');
const btnSaveContext = document.getElementById('btn-save-context');
const btnSystemOpen = document.getElementById('btn-system-open');

// State
let isGenerating = false;

// --- Chat Functionality ---

function addMessage(role, content) {
    const div = document.createElement('div');
    div.className = 'flex gap-4 max-w-3xl mx-auto w-full animate-fade-in';
    
    const isUser = role === 'user';
    
    div.innerHTML = `
        <div class="w-10 h-10 rounded-full ${isUser ? 'bg-slate-700' : 'bg-blue-500'} flex-shrink-0 flex items-center justify-center shadow-lg ${isUser ? '' : 'shadow-blue-500/20'}">
            <i data-lucide="${isUser ? 'user' : 'bot'}" class="text-white w-6 h-6"></i>
        </div>
        <div class="flex-1 space-y-2 min-w-0">
            <div class="flex items-baseline gap-2">
                <span class="font-semibold text-white">${isUser ? 'You' : 'OmniAgent'}</span>
                <span class="text-xs text-slate-500">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            </div>
            <div class="prose prose-invert max-w-none text-slate-300 markdown-content break-words">
                ${isUser ? `<p>${content}</p>` : ''}
            </div>
        </div>
    `;
    
    chatContainer.appendChild(div);
    lucide.createIcons({ root: div });
    scrollToBottom();
    
    return div.querySelector('.markdown-content');
}

function scrollToBottom() {
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

async function handleSend() {
    const message = userInput.value.trim();
    if (!message || isGenerating) return;

    // Reset input
    userInput.value = '';
    userInput.style.height = 'auto';
    
    // Add user message
    addMessage('user', message);
    
    // Add bot placeholder
    const botContentDiv = addMessage('assistant', '');
    const loadingSpan = document.createElement('span');
    loadingSpan.className = 'flex gap-1 items-center mt-1';
    loadingSpan.innerHTML = `
        <span class="w-2 h-2 bg-slate-500 rounded-full typing-dot"></span>
        <span class="w-2 h-2 bg-slate-500 rounded-full typing-dot"></span>
        <span class="w-2 h-2 bg-slate-500 rounded-full typing-dot"></span>
    `;
    botContentDiv.appendChild(loadingSpan);
    
    isGenerating = true;
    btnSend.disabled = true;
    
    let fullResponse = "";

    try {
        const response = await fetch('http://localhost:8000/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        // Remove loading indicator
        botContentDiv.innerHTML = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            fullResponse += chunk;
            
            // Render markdown
            botContentDiv.innerHTML = marked.parse(fullResponse);
            scrollToBottom();
        }

    } catch (error) {
        botContentDiv.innerHTML = `<p class="text-red-400">Error: ${error.message}</p>`;
    } finally {
        isGenerating = false;
        btnSend.disabled = false;
        userInput.focus();
    }
}

// Input handling
userInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSend();
    }
});

userInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight) + 'px';
});

btnSend.addEventListener('click', handleSend);

// --- Context Management ---

async function loadContext() {
    try {
        const res = await fetch('http://localhost:8000/context');
        const data = await res.json();
        contextEditor.value = data.content;
    } catch (e) {
        console.error("Failed to load context", e);
    }
}

async function saveContext() {
    const content = contextEditor.value;
    const btn = btnSaveContext;
    const originalText = btn.innerHTML;
    
    try {
        btn.innerHTML = `<i data-lucide="loader-2" class="w-4 h-4 animate-spin"></i> Saving...`;
        lucide.createIcons({ root: btn });
        
        await fetch('http://localhost:8000/context', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content })
        });
        
        btn.innerHTML = `<i data-lucide="check" class="w-4 h-4"></i> Saved!`;
        lucide.createIcons({ root: btn });
        setTimeout(() => {
            btn.innerHTML = originalText;
            lucide.createIcons({ root: btn });
        }, 2000);
        
    } catch (e) {
        btn.innerHTML = `<i data-lucide="alert-circle" class="w-4 h-4"></i> Error`;
        lucide.createIcons({ root: btn });
        console.error(e);
    }
}

function openModal() {
    loadContext();
    contextModal.classList.remove('hidden');
    // Trigger reflow
    void contextModal.offsetWidth;
    modalPanel.classList.remove('translate-x-full');
}

function closeModal() {
    modalPanel.classList.add('translate-x-full');
    setTimeout(() => {
        contextModal.classList.add('hidden');
    }, 300);
}

btnOpenContext.addEventListener('click', openModal);
btnViewContextModal.addEventListener('click', openModal);
btnCloseModal.addEventListener('click', closeModal);
modalBackdrop.addEventListener('click', closeModal);
btnSaveContext.addEventListener('click', saveContext);

btnSystemOpen.addEventListener('click', async () => {
    try {
        await fetch('http://localhost:8000/open-context', { method: 'POST' });
    } catch (e) {
        console.error(e);
    }
});

// Initial Load
userInput.focus();
