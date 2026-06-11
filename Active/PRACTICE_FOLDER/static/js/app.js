// Bloom's Taxonomy Learning App JavaScript

class BloomLearningApp {
    constructor() {
        this.userProfile = null;
        this.currentLevel = 'remember';
        this.websocket = null;
        this.clientId = this.generateClientId();
        this.init();
    }

    init() {
        this.loadUserProfile();
        this.setupEventListeners();
        this.setupWebSocket();
        this.updateTopicDisplay();
    }

    generateClientId() {
        return 'client_' + Math.random().toString(36).substr(2, 9);
    }

    loadUserProfile() {
        console.log('Loading user profile...');
        const storedProfile = localStorage.getItem('userProfile');
        console.log('Stored profile:', storedProfile);
        
        if (storedProfile) {
            try {
                this.userProfile = JSON.parse(storedProfile);
                console.log('Profile loaded successfully:', this.userProfile);
                this.updateTopicDisplay();
            } catch (error) {
                console.error('Error parsing profile:', error);
                this.fetchProfileFromServer();
            }
        } else {
            console.log('No profile found in localStorage, fetching from server...');
            this.fetchProfileFromServer();
        }
    }
    
    async fetchProfileFromServer() {
        try {
            console.log('Attempting to fetch profile from server...');
            // Try to get profile from server session
            const response = await fetch('/api/get-profile');
            console.log('Profile fetch response:', response.status);
            
            if (response.ok) {
                const data = await response.json();
                console.log('Profile fetched from server:', data);
                this.userProfile = data.profile;
                localStorage.setItem('userProfile', JSON.stringify(this.userProfile));
                this.updateTopicDisplay();
            } else {
                console.log('No profile found on server, redirecting to home...');
                window.location.href = '/';
            }
        } catch (error) {
            console.error('Error fetching profile from server:', error);
            window.location.href = '/';
        }
    }

    setupEventListeners() {
        // Chat panel toggle
        document.getElementById('chatToggle').addEventListener('click', () => {
            this.toggleChatPanel();
        });

        document.getElementById('closeChat').addEventListener('click', () => {
            this.toggleChatPanel();
        });

        // Chat functionality
        document.getElementById('sendMessage').addEventListener('click', () => {
            this.sendChatMessage();
        });

        document.getElementById('chatInput').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendChatMessage();
            }
        });

        // Generate content buttons
        document.querySelectorAll('.generate-content').forEach(button => {
            button.addEventListener('click', (e) => {
                const level = e.target.getAttribute('data-level');
                this.generateContent(level);
            });
        });

        // Tab change listeners
        document.querySelectorAll('[data-bs-toggle="tab"]').forEach(tab => {
            tab.addEventListener('shown.bs.tab', (e) => {
                const target = e.target.getAttribute('data-bs-target');
                this.currentLevel = target.substring(1); // Remove #
            });
        });
    }

    setupWebSocket() {
        const wsScheme = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${wsScheme}//${window.location.host}/ws/chat/${this.clientId}`;
        
        this.websocket = new WebSocket(wsUrl);
        
        this.websocket.onopen = () => {
            console.log('WebSocket connection established');
        };

        this.websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'ai_response') {
                this.displayChatMessage(data.message, 'ai');
            }
        };

        this.websocket.onclose = () => {
            console.log('WebSocket connection closed');
            // Attempt to reconnect after 3 seconds
            setTimeout(() => {
                this.setupWebSocket();
            }, 3000);
        };

        this.websocket.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    }

    toggleChatPanel() {
        const chatPanel = document.getElementById('chatPanel');
        const mainContent = document.getElementById('mainContent');
        
        if (chatPanel.style.display === 'none' || chatPanel.style.display === '') {
            chatPanel.style.display = 'block';
            setTimeout(() => {
                chatPanel.classList.add('show');
                mainContent.classList.add('chat-open');
            }, 10);
        } else {
            chatPanel.classList.remove('show');
            mainContent.classList.remove('chat-open');
            setTimeout(() => {
                chatPanel.style.display = 'none';
            }, 300);
        }
    }

    sendChatMessage() {
        const input = document.getElementById('chatInput');
        const message = input.value.trim();
        
        if (message && this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            // Display user message
            this.displayChatMessage(message, 'user');
            
            // Send message to server
            const messageData = {
                message: message,
                context: `Learning topic: ${this.userProfile.topic}, Current level: ${this.currentLevel}`
            };
            
            this.websocket.send(JSON.stringify(messageData));
            
            // Clear input
            input.value = '';
            
            // Show loading indicator
            this.showLoadingIndicator();
        }
    }

    displayChatMessage(message, sender) {
        const chatMessages = document.getElementById('chatMessages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${sender} mb-3`;
        
        const timestamp = new Date().toLocaleTimeString();
        
        messageDiv.innerHTML = `
            <div class="message-content">${this.escapeHtml(message)}</div>
            <div class="timestamp">${timestamp}</div>
        `;
        
        // Remove loading indicator if present
        const loadingIndicator = chatMessages.querySelector('.loading-indicator');
        if (loadingIndicator) {
            loadingIndicator.remove();
        }
        
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    showLoadingIndicator() {
        const chatMessages = document.getElementById('chatMessages');
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'loading-indicator text-center py-2';
        loadingDiv.innerHTML = '<div class="loading-spinner"></div>';
        chatMessages.appendChild(loadingDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    updateTopicDisplay() {
        if (this.userProfile) {
            document.getElementById('topicTitle').textContent = this.userProfile.topic;
            document.getElementById('learningObjectives').textContent = this.userProfile.learning_objectives;
        }
    }

    async generateContent(level) {
        const contentArea = document.getElementById(`${level}-content`);
        const button = document.querySelector(`[data-level="${level}"]`);
        
        console.log(`Generating content for level: ${level}`);
        console.log('User profile:', this.userProfile);
        
        // Show loading state
        button.innerHTML = '<div class="loading-spinner me-2"></div>Generating...';
        button.disabled = true;
        
        contentArea.innerHTML = `
            <div class="text-center py-5">
                <div class="loading-spinner mb-3"></div>
                <p class="text-muted">Generating ${level} level content...</p>
            </div>
        `;
        
        try {
            const requestData = {
                ...this.userProfile,
                current_level: level
            };
            
            console.log('Sending request data:', requestData);
            
            const response = await fetch('/api/generate-content', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(requestData)
            });
            
            console.log('Response status:', response.status);
            const data = await response.json();
            console.log('Response data:', data);
            
            if (data.error) {
                throw new Error(data.error);
            }
            
            // Display the generated content
            contentArea.innerHTML = `
                <div class="fade-in">
                    ${data.content}
                </div>
            `;
            
            // Add interactive elements
            this.addInteractiveElements(contentArea);
            
        } catch (error) {
            console.error('Error generating content:', error);
            contentArea.innerHTML = `
                <div class="alert alert-error-custom">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    Error generating content: ${error.message}
                </div>
            `;
        } finally {
            // Reset button state
            button.innerHTML = '<i class="fas fa-magic me-2"></i>Generate Content';
            button.disabled = false;
        }
    }

    addInteractiveElements(container) {
        // Add flashcard functionality
        const flashcards = container.querySelectorAll('.flashcard');
        flashcards.forEach(card => {
            card.addEventListener('click', () => {
                card.classList.toggle('flipped');
            });
        });
        
        // Add interactive quiz elements
        const quizOptions = container.querySelectorAll('.quiz-option');
        quizOptions.forEach(option => {
            option.addEventListener('click', (e) => {
                // Remove previous selections
                const parent = e.target.parentElement;
                parent.querySelectorAll('.quiz-option').forEach(opt => {
                    opt.classList.remove('selected', 'correct', 'incorrect');
                });
                
                // Mark selected
                e.target.classList.add('selected');
                
                // Check if correct (you can add data-correct attribute to correct options)
                if (e.target.getAttribute('data-correct') === 'true') {
                    e.target.classList.add('correct');
                } else {
                    e.target.classList.add('incorrect');
                    // Show correct answer
                    parent.querySelector('[data-correct="true"]')?.classList.add('correct');
                }
            });
        });
        
        // Add progress tracking
        this.trackProgress();
    }

    trackProgress() {
        // Mark current level as completed
        const currentTab = document.querySelector(`#${this.currentLevel}-tab`);
        if (currentTab) {
            currentTab.classList.add('completed');
        }
        
        // Enable next level (simplified logic)
        const levels = ['remember', 'understand', 'apply', 'analyze', 'evaluate', 'create'];
        const currentIndex = levels.indexOf(this.currentLevel);
        if (currentIndex < levels.length - 1) {
            const nextLevel = levels[currentIndex + 1];
            const nextTab = document.querySelector(`#${nextLevel}-tab`);
            if (nextTab) {
                nextTab.disabled = false;
                nextTab.style.opacity = '1';
            }
        }
    }

    // Utility methods
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `alert alert-${type === 'error' ? 'danger' : type} alert-custom`;
        notification.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-triangle' : 'info-circle'} me-2"></i>
            ${message}
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }
}

// Initialize the app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.bloomApp = new BloomLearningApp();
});

// Add some CSS for interactive elements
const additionalStyles = `
    .quiz-option {
        cursor: pointer;
        padding: 12px;
        margin: 8px 0;
        border: 2px solid var(--border-color);
        border-radius: 12px;
        transition: all 0.3s ease;
    }
    
    .quiz-option:hover {
        border-color: var(--primary-color);
        background-color: rgba(79, 70, 229, 0.05);
    }
    
    .quiz-option.selected {
        border-color: var(--primary-color);
        background-color: rgba(79, 70, 229, 0.1);
    }
    
    .quiz-option.correct {
        border-color: var(--success-color);
        background-color: rgba(16, 185, 129, 0.1);
    }
    
    .quiz-option.incorrect {
        border-color: var(--danger-color);
        background-color: rgba(239, 68, 68, 0.1);
    }
    
    .nav-link:disabled {
        opacity: 0.5;
        cursor: not-allowed;
    }
    
    .nav-link.completed {
        background-color: var(--success-color) !important;
        color: white !important;
    }
`;

// Inject additional styles
const styleSheet = document.createElement('style');
styleSheet.textContent = additionalStyles;
document.head.appendChild(styleSheet);