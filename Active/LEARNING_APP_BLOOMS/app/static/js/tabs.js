// =======================
// tabs.js (full rewrite)
// Manages Bloom's Taxonomy tabs and their active states.
// Relies on `window.appState` and `window.loadBloomLevelContent` from main.js
// =======================

// Bloom's Taxonomy levels (must match those in main.js)
const BLOOM_LEVELS = [
    'remember',
    'understand',
    'apply',
    'analyze',
    'evaluate',
    'create'
];

document.addEventListener('DOMContentLoaded', () => {
    // Set up tab click handlers
    BLOOM_LEVELS.forEach(level => {
        const tab = document.getElementById(`${level}-tab`);
        if (tab) {
            tab.addEventListener('click', () => handleTabClick(level));
        }
    });

    // Initialize the active tab based on appState or default to 'remember'
    const initialLevel = window.appState?.currentBloomLevel || 'remember';
    activateTab(initialLevel);
});

// Handles a click on a Bloom's level tab
function handleTabClick(level) {
    // Only proceed if the clicked tab is different from the currently active one
    if (window.appState.currentBloomLevel === level) {
        return;
    }

    // Update the app state to reflect the new active Bloom level
    window.appState.currentBloomLevel = level;

    // Visually activate the new tab and deactivate others
    activateTab(level);

    // If a component is currently selected, load its content for the new Bloom level
    if (window.appState.currentComponent) {
        window.loadBloomLevelContent(level);
    } else {
        // Clear content area if no component is selected, even when switching tabs
        BLOOM_LEVELS.forEach(lvl => {
            const contentElement = document.getElementById(`${lvl}Content`);
            if(contentElement) contentElement.innerHTML = '<div class="alert alert-info fade-in">Select a component to view learning content.</div>';
        });
    }
}

// Activates a specific tab, updating its visual state and associated content panel
function activateTab(levelToActivate) {
    BLOOM_LEVELS.forEach(level => {
        const tabButton = document.getElementById(`${level}-tab`);
        const contentPanel = document.getElementById(`${level}Content`);

        if (tabButton) {
            if (level === levelToActivate) {
                tabButton.classList.add('active');
                tabButton.setAttribute('aria-selected', 'true');
            } else {
                tabButton.classList.remove('active');
                tabButton.setAttribute('aria-selected', 'false');
            }
        }

        if (contentPanel) {
            if (level === levelToActivate) {
                contentPanel.classList.add('show', 'active'); // Bootstrap classes for showing tab content
            } else {
                contentPanel.classList.remove('show', 'active');
            }
        }
    });
}