// =======================
// Main application state
// =======================
const appState = {
    currentTopic: null,
    currentComponent: null,
    currentBloomLevel: 'remember',
    chatSessionId: null
};

// =======================
// DOM Elements
// =======================
const chatOverlay = document.getElementById('chatOverlay');
const toggleChatBtn = document.getElementById('toggleChat');
const closeChatBtn = document.getElementById('closeChat');
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendMessageBtn = document.getElementById('sendMessage');
const startLearningBtn = document.getElementById('startLearning');
const newTopicBtn = document.getElementById('newTopicBtn');
const topicForm = document.getElementById('topicForm');
const componentsContainer = document.getElementById('componentsContainer');
const addComponentBtn = document.getElementById('addComponent');
const saveTopicBtn = document.getElementById('saveTopic');
const topicModal = new bootstrap.Modal(document.getElementById('topicModal'));

// Bloom levels
const BLOOM_LEVELS = ['remember', 'understand', 'apply', 'analyze', 'evaluate', 'create'];

// =======================
// Initialization
// =======================
document.addEventListener('DOMContentLoaded', () => {
    appState.chatSessionId = localStorage.getItem('chatSessionId') || generateUUID();
    localStorage.setItem('chatSessionId', appState.chatSessionId);

    setupEventListeners();
    loadChatHistory();
    initializeTabs();
});

// =======================
// Event Listeners
// =======================
function setupEventListeners() {
    toggleChatBtn?.addEventListener('click', toggleChat);
    closeChatBtn?.addEventListener('click', toggleChat);
    sendMessageBtn?.addEventListener('click', sendMessage);
    messageInput?.addEventListener('keypress', e => { if (e.key === 'Enter') sendMessage(); });

    startLearningBtn?.addEventListener('click', showTopicModal);
    newTopicBtn?.addEventListener('click', showTopicModal);
    addComponentBtn?.addEventListener('click', addComponentField);
    saveTopicBtn?.addEventListener('click', saveTopic);

    document.addEventListener('click', e => {
        const componentEl = e.target.closest('.component-item');
        if (componentEl) selectComponent(componentEl.dataset.id);
    });
}

// =======================
// Chat Functions
// =======================
function toggleChat() {
    chatOverlay.classList.toggle('active');
    if (chatOverlay.classList.contains('active')) {
        messageInput.focus();
        scrollChatToBottom();
        if (!localStorage.getItem('chatInitialized')) {
            addMessageToChat("Hello! I'm your AI learning assistant. I can help you create and organize learning topics.", 'assistant');
            localStorage.setItem('chatInitialized', 'true');
        }
    }
}

async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message) return;

    addMessageToChat(message, 'user');
    messageInput.value = '';
    messageInput.disabled = true;
    const typingIndicator = addTypingIndicator();

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                message: message,
                session_id: appState.chatSessionId,
                current_topic: appState.currentTopic,
                current_component: appState.currentComponent,
                bloom_level: appState.currentBloomLevel
            })
        });

        typingIndicator.remove();

        if (response.ok) {
            const data = await response.json();
            if (data.response) addMessageToChat(data.response, 'assistant');
            if (data.suggested_components) handleSuggestedComponents(data.suggested_components);
            if (data.topic_created) loadTopics();
        } else throw new Error('Failed to get response from server');

    } catch (error) {
        console.error('Error sending message:', error);
        addMessageToChat("Sorry, I encountered an error. Please try again.", 'assistant');
    } finally {
        messageInput.disabled = false;
        messageInput.focus();
    }
}

function addMessageToChat(message, sender, isHTML = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;
    messageDiv.innerHTML = isHTML ? message : message
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/\n/g, '<br>');
    chatMessages.appendChild(messageDiv);
    scrollChatToBottom();
    messageDiv.scrollIntoView({ behavior: 'smooth' });
}

function addTypingIndicator() {
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message assistant typing';
    typingDiv.innerHTML = `
        <div class="typing-indicator">
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
        </div>`;
    chatMessages.appendChild(typingDiv);
    scrollChatToBottom();
    return typingDiv;
}

async function loadChatHistory() {
    try {
        const response = await fetch(`/api/chat/history/${appState.chatSessionId}`);
        if (response.ok) {
            const messages = await response.json();
            messages.forEach(msg => addMessageToChat(msg.content, msg.is_user ? 'user' : 'assistant'));
            scrollChatToBottom();
        }
    } catch (error) {
        console.error('Error loading chat history:', error);
    }
}

function scrollChatToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// =======================
// Suggested Components
// =======================
function handleSuggestedComponents(components) {
    if (!components || !components.length) return;

    const message = document.createElement('div');
    message.className = 'suggested-components';
    message.innerHTML = `
        <p>I can help you break this down into manageable components. Here are some suggestions:</p>
        <div class="component-suggestions">
            ${components.map(comp => `
                <div class="suggestion-item d-flex justify-content-between align-items-center mb-1" data-component="${comp}">
                    <span>${comp}</span>
                    <button class="btn btn-sm btn-outline-primary add-component" data-component="${comp}">
                        <i class="fas fa-plus"></i> Add
                    </button>
                </div>
            `).join('')}
        </div>
    `;

    message.querySelectorAll('.add-component').forEach(button => {
        button.addEventListener('click', async e => {
            e.stopPropagation();
            await addComponent(button.dataset.component);
            button.disabled = true;
            button.innerHTML = '<i class="fas fa-check"></i> Added';
        });
    });

    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant';
    messageDiv.appendChild(message);
    chatMessages.appendChild(messageDiv);
    scrollChatToBottom();
}

// =======================
// Topic Modal & Components
// =======================
function showTopicModal() {
    if (!topicForm) return;
    topicForm.reset();
    componentsContainer.innerHTML = '';
    addComponentField();
    topicModal.show();
}

function addComponentField() {
    const div = document.createElement('div');
    div.className = 'component-field mb-2 d-flex';
    div.innerHTML = `
        <input type="text" class="form-control me-2" placeholder="Component title" required>
        <button type="button" class="btn btn-outline-danger remove-component">
            <i class="fas fa-times"></i>
        </button>
    `;
    div.querySelector('.remove-component').addEventListener('click', () => div.remove());
    componentsContainer.appendChild(div);
}

async function saveTopic() {
    if (!topicForm.checkValidity()) { topicForm.reportValidity(); return; }

    const title = document.getElementById('topicTitle').value;
    const description = document.getElementById('topicDescription').value;
    const components = Array.from(document.querySelectorAll('.component-field input[type="text"]'))
        .map(f => ({ title: f.value, description: '' }));

    if (!components.length) { alert('Please add at least one component'); return; }

    try {
        const response = await fetch('/api/topics', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ title, description, components })
        });
        if (!response.ok) throw new Error('Failed to save topic');

        const data = await response.json();
        topicModal.hide();
        loadTopic(data.topic.id);

    } catch (error) {
        console.error('Error saving topic:', error);
        alert('Failed to save topic. Please try again.');
    }
}

// =======================
// Component Management
// =======================
async function addComponent(componentName) {
    if (!appState.currentTopic) {
        const topicTitle = prompt('Enter a title for this learning topic:');
        if (!topicTitle) return;

        try {
            const response = await fetch('/api/topics', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ title: topicTitle, description: 'Created from chat suggestion' })
            });

            if (response.ok) {
                const data = await response.json();
                appState.currentTopic = data.id;
                await addComponentToTopic(componentName);
            }
        } catch (error) {
            console.error('Error creating topic:', error);
            alert('Failed to create topic. Please try again.');
        }
    } else {
        await addComponentToTopic(componentName);
    }
}

async function addComponentToTopic(componentName) {
    try {
        const response = await fetch(`/api/topics/${appState.currentTopic}/components`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ name: componentName, description: '' })
        });

        if (response.ok) {
            if (typeof loadComponents === 'function') loadComponents();
            addMessageToChat(`Added "${componentName}" to your learning components.`, 'assistant');
        }
    } catch (error) {
        console.error('Error adding component:', error);
        addMessageToChat('Could not add component. Please try again.', 'assistant');
    }
}

// =======================
// Load Topic & Components
// =======================
async function loadTopic(topicId) {
    try {
        const response = await fetch(`/api/topics/${topicId}`);
        if (!response.ok) throw new Error('Failed to load topic');

        const data = await response.json();
        appState.currentTopic = data.topic;

        document.getElementById('welcome-screen').style.display = 'none';
        document.getElementById('topicView').style.display = 'block';
        document.getElementById('topicBreadcrumb').textContent = data.topic.title;

        loadComponents(data.components);

        if (data.components.length > 0) selectComponent(data.components[0].id);
    } catch (error) {
        console.error('Error loading topic:', error);
    }
}

function loadComponents(components) {
    const list = document.getElementById('componentList');
    list.innerHTML = '';
    components.forEach(comp => {
        const item = document.createElement('a');
        item.href = '#';
        item.className = 'list-group-item list-group-item-action component-item';
        item.dataset.id = comp.id;
        item.innerHTML = `<h6>${comp.title}</h6><small class="text-muted">${comp.description || 'No description'}</small>`;
        list.appendChild(item);
    });
}

// =======================
// Component Selection & Bloom
// =======================
function selectComponent(componentId) {
    document.querySelectorAll('.component-item').forEach(item =>
        item.classList.toggle('active', item.dataset.id === componentId)
    );

    appState.currentComponent = componentId;

    // Only load active Bloom level initially
    loadBloomLevelContent(appState.currentBloomLevel);
}

// =======================
// Bloom Tabs
// =======================
function initializeTabs() {
    BLOOM_LEVELS.forEach(level => {
        const tab = document.getElementById(`${level}-tab`);
        tab?.addEventListener('click', () => handleTabClick(level));
    });
    activateTab(appState.currentBloomLevel);
}

function handleTabClick(level) {
    if (level === appState.currentBloomLevel) return;
    appState.currentBloomLevel = level;
    activateTab(level);

    if (appState.currentComponent) loadBloomLevelContent(level);
}

function activateTab(level) {
    BLOOM_LEVELS.forEach(lvl => {
        const tab = document.getElementById(`${lvl}-tab`);
        const content = document.getElementById(`${lvl}Content`);
        if (tab) {
            tab.classList.toggle('active', lvl === level);
            tab.setAttribute('aria-selected', lvl === level ? 'true' : 'false');
        }
        if (content) {
            content.classList.toggle('show', lvl === level);
            content.classList.toggle('active', lvl === level);
        }
    });
}

// =======================
// Load Bloom Level Content
// =======================
async function loadBloomLevelContent(level) {
    if (!appState.currentComponent) return;

    const contentElement = document.getElementById(`${level}Content`);
    if (!contentElement) return;

    // Spinner while loading
    contentElement.innerHTML = `
        <div class="text-center py-5">
            <div class="spinner-border text-primary" role="status"><span class="visually-hidden">Loading...</span></div>
            <p class="mt-2">Loading content...</p>
        </div>
    `;

    try {
        const response = await fetch(`/api/components/${appState.currentComponent}/content/${level}`);
        if (!response.ok) throw new Error(`Failed to load ${level} content`);

        const data = await response.json();
        renderBloomContent(contentElement, data.content || data);

    } catch (error) {
        console.error(`Error loading ${level} content:`, error);
        contentElement.innerHTML = `<div class="alert alert-danger">Failed to load content. Please try again later.</div>`;
    }
}

// =======================
// Render Bloom Content - Full Dynamic Version
// =======================
function renderBloomContent(container, content) {
    let html = '';

    // -----------------------
    // REMEMBER: array of terms
    // -----------------------
    if (Array.isArray(content) && content.every(item => item.term && item.definition)) {
        html = '<div class="row row-cols-1 row-cols-md-2 g-3">';
        content.forEach(term => {
            html += `
                <div class="col">
                    <div class="card h-100 shadow-sm">
                        <div class="card-body">
                            <h5 class="card-title">${term.term}</h5>
                            <p class="card-text">${term.definition}</p>
                        </div>
                    </div>
                </div>`;
        });
        html += '</div>';

    // -----------------------
    // UNDERSTAND: concept explanations, examples, analogy, comparison
    // -----------------------
    } else if (content.concept || content.explanation || content.example || content.analogy || content.comparison) {
        html = `
            <div class="card shadow-sm mb-3">
                <div class="card-body">
                    ${content.concept ? `<p><strong>Concept:</strong> ${content.concept}</p>` : ''}
                    ${content.explanation ? `<p><strong>Explanation:</strong> ${content.explanation}</p>` : ''}
                    ${content.example ? `<p><strong>Example:</strong> ${content.example}</p>` : ''}
                    ${content.analogy ? `<p><strong>Analogy:</strong> ${content.analogy}</p>` : ''}
                    ${content.comparison ? `<p><strong>Comparison:</strong> ${content.comparison}</p>` : ''}
                </div>
            </div>`;

    // -----------------------
    // APPLY: exercises
    // -----------------------
    } else if (Object.keys(content).some(k => k.toLowerCase().includes('exercise'))) {
        html = '<div class="accordion" id="applyAccordion">';
        Object.entries(content).forEach(([key, ex], i) => {
            const exId = `apply${i}`;
            html += `
                <div class="accordion-item">
                    <h2 class="accordion-header" id="heading${exId}">
                        <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#collapse${exId}" aria-expanded="false" aria-controls="collapse${exId}">
                            ${key}
                        </button>
                    </h2>
                    <div id="collapse${exId}" class="accordion-collapse collapse" aria-labelledby="heading${exId}" data-bs-parent="#applyAccordion">
                        <div class="accordion-body">
                            ${ex.problem ? `<p><strong>Problem:</strong> ${ex.problem}</p>` : ''}
                            ${ex.solution ? `<p><strong>Solution:</strong> ${ex.solution}</p>` : ''}
                        </div>
                    </div>
                </div>`;
        });
        html += '</div>';

    // -----------------------
    // ANALYZE: answers or questions
    // -----------------------
    } else if (content.answers || content.questions) {
        const items = content.answers || content.questions;
        html = '<div class="accordion" id="analyzeAccordion">';
        items.forEach((item, i) => {
            const aId = `analyze${i}`;
            html += `
                <div class="accordion-item">
                    <h2 class="accordion-header" id="heading${aId}">
                        <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#collapse${aId}" aria-expanded="false" aria-controls="collapse${aId}">
                            ${item.question ? `Question ${i+1}` : `Item ${i+1}`}
                        </button>
                    </h2>
                    <div id="collapse${aId}" class="accordion-collapse collapse" aria-labelledby="heading${aId}" data-bs-parent="#analyzeAccordion">
                        <div class="accordion-body">
                            ${item.question ? `<p><strong>Question:</strong> ${item.question}</p>` : ''}
                            ${item.answer ? `<p><strong>Answer:</strong> ${item.answer}</p>` : ''}
                        </div>
                    </div>
                </div>`;
        });
        html += '</div>';

    // -----------------------
    // EVALUATE: evaluation criteria and scenarios
    // -----------------------
    } else if (content.evaluation_criteria || content.scenarios) {
        html += '<div class="mb-3">';
        if (content.evaluation_criteria) {
            html += '<h5>Evaluation Criteria</h5><ul>';
            content.evaluation_criteria.forEach(c => {
                html += `<li><strong>${c.criteria}:</strong> ${c.description}</li>`;
            });
            html += '</ul>';
        }
        if (content.scenarios) {
            html += '<h5>Scenarios</h5>';
            content.scenarios.forEach((s, i) => {
                html += `
                    <div class="card mb-2 shadow-sm">
                        <div class="card-body">
                            <p><strong>Scenario ${i+1}:</strong> ${s.scenario}</p>
                            <p><strong>Criteria Scores:</strong> ${Object.entries(s.criteria_scores || {}).map(([k,v]) => `${k}: ${v}`).join(', ')}</p>
                        </div>
                    </div>`;
            });
        }
        html += '</div>';

    // -----------------------
    // CREATE: project-based tasks
    // -----------------------
    } else if (content.project_title || content.project_description) {
        html += `
            <div class="card shadow-sm">
                <div class="card-body">
                    ${content.project_title ? `<h5>${content.project_title}</h5>` : ''}
                    ${content.project_description ? `<p>${content.project_description}</p>` : ''}
                    ${content.requirements ? `<h6>Requirements:</h6><ul>${Object.values(content.requirements).map(r => `<li>${r}</li>`).join('')}</ul>` : ''}
                    ${content.success_criteria ? `<h6>Success Criteria:</h6><ul>${Object.values(content.success_criteria).map(r => `<li>${r}</li>`).join('')}</ul>` : ''}
                </div>
            </div>`;

    // -----------------------
    // Fallback: show raw JSON if nothing else matches
    // -----------------------
    } else {
        html = `<pre class="p-3 bg-light border rounded">${JSON.stringify(content, null, 2)}</pre>`;
    }

    container.innerHTML = html;
}


// =======================
// UUID Helper
// =======================
function generateUUID() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
        const r = Math.random()*16|0, v = c === 'x' ? r : (r&0x3|0x8);
        return v.toString(16);
    });
}

// =======================
// Expose globals
// =======================
window.appState = appState;
window.loadTopic = loadTopic;
