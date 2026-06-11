// BROWSEE Web UI - React-style JavaScript Application

class BrowseeApp {
    constructor() {
        this.ws = null;
        this.isConnected = false;
        this.messageHistory = [];
        this.isTyping = false;
        
        // DOM elements
        this.elements = {
            messagesArea: document.getElementById('messagesArea'),
            messageInput: document.getElementById('messageInput'),
            sendButton: document.getElementById('sendButton'),
            statusDot: document.getElementById('statusDot'),
            statusText: document.getElementById('statusText'),
            typingIndicator: document.getElementById('typingIndicator')
        };
        
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.connectWebSocket();
        this.setupQuickActions();
        this.autoResizeTextarea();
    }
    
    // WebSocket Management
    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;
        
        try {
            this.ws = new WebSocket(wsUrl);
            
            this.ws.onopen = () => {
                this.handleConnectionOpen();
            };
            
            this.ws.onmessage = (event) => {
                this.handleMessage(JSON.parse(event.data));
            };
            
            this.ws.onclose = () => {
                this.handleConnectionClose();
            };
            
            this.ws.onerror = (error) => {
                this.handleConnectionError(error);
            };
            
        } catch (error) {
            console.error('WebSocket connection failed:', error);
            this.updateConnectionStatus(false, 'Connection failed');
        }
    }
    
    handleConnectionOpen() {
        this.isConnected = true;
        this.updateConnectionStatus(true, 'Connected');
        this.elements.sendButton.disabled = false;
        console.log('Connected to BROWSEE');
    }
    
    handleConnectionClose() {
        this.isConnected = false;
        this.updateConnectionStatus(false, 'Disconnected');
        this.elements.sendButton.disabled = true;
        
        // Attempt to reconnect after 3 seconds
        setTimeout(() => {
            if (!this.isConnected) {
                this.updateConnectionStatus(false, 'Reconnecting...');
                this.connectWebSocket();
            }
        }, 3000);
    }
    
    handleConnectionError(error) {
        console.error('WebSocket error:', error);
        this.updateConnectionStatus(false, 'Connection error');
    }
    
    handleMessage(data) {
        const { type, message, timestamp } = data;
        
        switch (type) {
            case 'assistant':
                this.hideTypingIndicator();
                this.addMessage(message, 'assistant');
                
                // Update memory status if available
                if (data.memory_count !== undefined) {
                    this.updateMemoryStatus(data.memory_count);
                }
                break;
            case 'typing':
                this.showTypingIndicator();
                break;
            case 'error':
                this.hideTypingIndicator();
                this.addMessage(message, 'error');
                break;
            default:
                this.addMessage(message, type);
        }
    }
    
    // UI State Management
    updateConnectionStatus(connected, text) {
        this.elements.statusDot.className = `status-dot ${connected ? 'connected' : ''}`;
        this.elements.statusText.textContent = text;
    }
    
    updateMemoryStatus(count) {
        const memoryElement = document.getElementById('memoryStatus');
        if (memoryElement) {
            memoryElement.textContent = `Memory: ${count} interactions`;
            memoryElement.style.display = count > 0 ? 'block' : 'none';
        }
    }
    
    showTypingIndicator() {
        if (!this.isTyping) {
            this.isTyping = true;
            this.elements.typingIndicator.style.display = 'flex';
            this.scrollToBottom();
        }
    }
    
    hideTypingIndicator() {
        if (this.isTyping) {
            this.isTyping = false;
            this.elements.typingIndicator.style.display = 'none';
        }
    }
    
    // Message Management
    addMessage(content, type = 'user') {
        // Remove welcome message if it exists
        const welcomeMessage = this.elements.messagesArea.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }
        
        const messageElement = this.createMessageElement(content, type);
        this.elements.messagesArea.appendChild(messageElement);
        
        // Store in history
        this.messageHistory.push({ content, type, timestamp: new Date() });
        
        this.scrollToBottom();
    }
    
    createMessageElement(content, type) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        
        // Process markdown-like content
        contentDiv.innerHTML = this.processMessageContent(content);
        
        messageDiv.appendChild(contentDiv);
        return messageDiv;
    }
    
    processMessageContent(content) {
        // Basic markdown processing
        let processed = content
            // Bold text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            // Italic text
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            // Code blocks
            .replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
            // Inline code
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            // Line breaks
            .replace(/\n/g, '<br>');
        
        return processed;
    }
    
    scrollToBottom() {
        setTimeout(() => {
            this.elements.messagesArea.scrollTop = this.elements.messagesArea.scrollHeight;
        }, 100);
    }
    
    // Input Handling
    setupEventListeners() {
        // Send button click
        this.elements.sendButton.addEventListener('click', () => {
            this.sendMessage();
        });
        
        // Input field events
        this.elements.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        this.elements.messageInput.addEventListener('input', () => {
            this.updateSendButton();
            this.autoResizeTextarea();
        });
        
        // Focus input on load
        this.elements.messageInput.focus();
    }
    
    setupQuickActions() {
        const quickActions = document.querySelectorAll('.quick-action');
        quickActions.forEach(action => {
            action.addEventListener('click', () => {
                const actionType = action.dataset.action;
                this.handleQuickAction(actionType);
            });
        });
        
        // Handle quick action buttons with data-action attributes
         document.querySelectorAll('.quick-action').forEach(button => {
             button.addEventListener('click', () => {
                 const action = button.getAttribute('data-action');
                 switch(action) {
                     case 'search':
                         this.setInputValue('Search for the latest news about artificial intelligence');
                         break;
                     case 'code':
                         this.setInputValue('Write a Python function to calculate the fibonacci sequence');
                         break;
                     case 'memory':
                         this.sendMessage('/memory');
                         break;
                     case 'clear-memory':
                         if (confirm('Are you sure you want to clear the conversation memory?')) {
                             this.sendMessage('/clear memory');
                         }
                         break;
                     case 'help':
                         this.setInputValue('What can you help me with?');
                         break;
                 }
             });
         });
    }
    
    handleQuickAction(actionType) {
        const prompts = {
            search: "Search for the latest news about artificial intelligence",
            code: "Write a Python function to calculate the factorial of a number",
            help: "What can you help me with? Show me some examples of what you can do."
        };
        
        if (prompts[actionType]) {
            this.elements.messageInput.value = prompts[actionType];
            this.updateSendButton();
            this.elements.messageInput.focus();
        }
    }
    
    autoResizeTextarea() {
        const textarea = this.elements.messageInput;
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    }
    
    updateSendButton() {
        const hasText = this.elements.messageInput.value.trim().length > 0;
        this.elements.sendButton.disabled = !hasText || !this.isConnected;
    }
    
    sendMessage() {
        const message = this.elements.messageInput.value.trim();
        
        if (!message || !this.isConnected) {
            return;
        }
        
        // Add user message to UI
        this.addMessage(message, 'user');
        
        // Send to server
        this.ws.send(JSON.stringify({ message }));
        
        // Clear input
        this.elements.messageInput.value = '';
        this.updateSendButton();
        this.autoResizeTextarea();
        
        // Focus back to input
        this.elements.messageInput.focus();
    }
    
    // Utility Methods
    formatTimestamp(date) {
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }
    
    // Public API for external interactions
    clearChat() {
        this.elements.messagesArea.innerHTML = '';
        this.messageHistory = [];
    }
    
    exportChat() {
        return this.messageHistory;
    }
    
    setTheme(theme) {
        document.body.className = `theme-${theme}`;
    }
}

// Component-like utilities
class UIComponents {
    static createLoader() {
        const loader = document.createElement('div');
        loader.className = 'loader';
        loader.innerHTML = `
            <div class="loader-spinner"></div>
            <span>Loading...</span>
        `;
        return loader;
    }
    
    static createToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        
        document.body.appendChild(toast);
        
        // Auto remove after 3 seconds
        setTimeout(() => {
            toast.remove();
        }, 3000);
        
        return toast;
    }
    
    static createModal(title, content) {
        const modal = document.createElement('div');
        modal.className = 'modal';
        modal.innerHTML = `
            <div class="modal-content">
                <div class="modal-header">
                    <h3>${title}</h3>
                    <button class="modal-close">&times;</button>
                </div>
                <div class="modal-body">
                    ${content}
                </div>
            </div>
        `;
        
        // Close functionality
        modal.querySelector('.modal-close').addEventListener('click', () => {
            modal.remove();
        });
        
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.remove();
            }
        });
        
        return modal;
    }
}

// State management (Redux-like)
class AppState {
    constructor() {
        this.state = {
            connected: false,
            messages: [],
            typing: false,
            theme: 'light'
        };
        this.listeners = [];
    }
    
    subscribe(listener) {
        this.listeners.push(listener);
        return () => {
            this.listeners = this.listeners.filter(l => l !== listener);
        };
    }
    
    dispatch(action) {
        this.state = this.reducer(this.state, action);
        this.listeners.forEach(listener => listener(this.state));
    }
    
    reducer(state, action) {
        switch (action.type) {
            case 'SET_CONNECTED':
                return { ...state, connected: action.payload };
            case 'ADD_MESSAGE':
                return { ...state, messages: [...state.messages, action.payload] };
            case 'SET_TYPING':
                return { ...state, typing: action.payload };
            case 'SET_THEME':
                return { ...state, theme: action.payload };
            default:
                return state;
        }
    }
}

// Initialize the application
let app;
let appState;

document.addEventListener('DOMContentLoaded', () => {
    app = new BrowseeApp();
    appState = new AppState();
    
    // Global error handling
    window.addEventListener('error', (e) => {
        console.error('Global error:', e.error);
        UIComponents.createToast('An error occurred. Please refresh the page.', 'error');
    });
    
    // Expose to global scope for debugging
    window.BrowseeApp = app;
    window.UIComponents = UIComponents;
    window.AppState = appState;
    
    console.log('🚀 BROWSEE Web UI initialized');
});

// Service Worker registration (for PWA capabilities)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/sw.js')
            .then(registration => {
                console.log('SW registered: ', registration);
            })
            .catch(registrationError => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}