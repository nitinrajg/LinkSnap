/**
 * LinkSnap - URL Shortener Frontend Application
 * Enhanced with Priority 1 UX improvements:
 * - Real-time form validation
 * - Accessibility enhancements
 * - Loading states
 * - Toast notifications
 * - Confetti celebration
 */

// ========================================
// Configuration
// ========================================
const API_BASE_URL = window.location.origin;
const STORAGE_KEY = 'linksnap_history';
const DEBOUNCE_DELAY = 500;

// ========================================
// DOM Elements
// ========================================
const elements = {
    // Navigation
    navLinks: document.querySelectorAll('.nav-link'),
    sections: document.querySelectorAll('.section'),

    // Error Alert
    errorAlert: document.getElementById('error-alert'),
    errorMessage: document.getElementById('error-message'),

    // Shorten Form
    shortenForm: document.getElementById('shorten-form'),
    urlInput: document.getElementById('url-input'),
    urlStatus: document.getElementById('url-status'),
    urlError: document.getElementById('url-error'),
    customCodeInput: document.getElementById('custom-code'),
    aliasStatus: document.getElementById('alias-status'),
    aliasCount: document.getElementById('alias-count'),
    aliasError: document.getElementById('alias-error'),
    aliasAvailability: document.getElementById('alias-availability'),
    submitBtn: document.getElementById('submit-btn'),

    // Result Card
    resultCard: document.getElementById('result-card'),
    resultUrl: document.getElementById('result-url'),
    resultOriginal: document.getElementById('result-original'),
    copyBtn: document.getElementById('copy-btn'),
    createAnotherBtn: document.getElementById('create-another-btn'),
    viewStatsBtn: document.getElementById('view-stats-btn'),

    // Stats Form
    statsForm: document.getElementById('stats-form'),
    statsCodeInput: document.getElementById('stats-code'),
    statsSubmitBtn: document.getElementById('stats-submit-btn'),
    statsEmpty: document.getElementById('stats-empty'),
    statsResult: document.getElementById('stats-result'),
    statClicks: document.getElementById('stat-clicks'),
    statCreated: document.getElementById('stat-created'),
    statLastClick: document.getElementById('stat-last-click'),
    statCode: document.getElementById('stat-code'),
    statOriginal: document.getElementById('stat-original'),

    // History
    historyList: document.getElementById('history-list'),
    clearHistoryBtn: document.getElementById('clear-history-btn'),

    // Toast
    toast: document.getElementById('toast'),

    // Confetti
    confettiContainer: document.getElementById('confetti-container')
};

// ========================================
// State
// ========================================
let currentShortCode = null;
let aliasCheckTimeout = null;
let isAliasAvailable = true;

// ========================================
// Utility Functions
// ========================================
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function isValidUrl(string) {
    try {
        const url = new URL(string);
        return url.protocol === 'http:' || url.protocol === 'https:';
    } catch (_) {
        return false;
    }
}

function isValidAlias(alias) {
    if (!alias) return true; // Empty is valid (optional field)
    const pattern = /^[a-zA-Z0-9_-]+$/;
    return pattern.test(alias) && alias.length >= 3 && alias.length <= 20;
}

function extractShortCode(input) {
    if (input.includes('/')) {
        const parts = input.split('/');
        return parts[parts.length - 1];
    }
    return input;
}

function formatRelativeTime(dateString) {
    if (!dateString) return 'Never';

    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;

    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (seconds < 60) return 'Just now';
    if (minutes < 60) return `${minutes} min${minutes > 1 ? 's' : ''} ago`;
    if (hours < 24) return `${hours} hour${hours > 1 ? 's' : ''} ago`;
    if (days < 7) return `${days} day${days > 1 ? 's' : ''} ago`;

    return date.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: date.getFullYear() !== now.getFullYear() ? 'numeric' : undefined
    });
}

function truncateUrl(url, maxLength = 50) {
    if (url.length <= maxLength) return url;
    return url.substring(0, maxLength) + '...';
}

// ========================================
// Error Handling
// ========================================
function showError(message) {
    elements.errorMessage.textContent = message;
    elements.errorAlert.classList.remove('hidden');
    elements.errorAlert.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function hideError() {
    elements.errorAlert.classList.add('hidden');
}

// ========================================
// Toast Notifications
// ========================================
function showToast(message, type = 'success') {
    const toast = elements.toast;
    const icon = toast.querySelector('.toast-icon');
    const messageEl = toast.querySelector('.toast-message');

    icon.textContent = type === 'success' ? '✓' : '✕';
    messageEl.textContent = message;
    toast.className = `toast ${type}`;

    requestAnimationFrame(() => {
        toast.classList.add('show');
    });

    setTimeout(() => {
        toast.classList.remove('show');
    }, 2500);
}

// ========================================
// Confetti Effect
// ========================================
function createConfetti() {
    const colors = ['#7C3AED', '#8B5CF6', '#A855F7', '#10B981', '#F59E0B', '#3B82F6'];
    const confettiCount = 50;

    for (let i = 0; i < confettiCount; i++) {
        const confetti = document.createElement('div');
        confetti.className = 'confetti';
        confetti.style.left = Math.random() * 100 + '%';
        confetti.style.backgroundColor = colors[Math.floor(Math.random() * colors.length)];
        confetti.style.animationDelay = Math.random() * 0.5 + 's';
        confetti.style.animationDuration = (2 + Math.random()) + 's';
        confetti.style.borderRadius = Math.random() > 0.5 ? '50%' : '0';
        elements.confettiContainer.appendChild(confetti);

        setTimeout(() => confetti.remove(), 3000);
    }
}

// ========================================
// Form Validation
// ========================================
function validateUrlInput() {
    const value = elements.urlInput.value.trim();

    if (!value) {
        elements.urlInput.classList.remove('valid', 'invalid');
        elements.urlStatus.classList.remove('valid', 'invalid');
        elements.urlError.classList.add('hidden');
        return false;
    }

    if (isValidUrl(value)) {
        elements.urlInput.classList.remove('invalid');
        elements.urlInput.classList.add('valid');
        elements.urlStatus.classList.remove('invalid');
        elements.urlStatus.classList.add('valid');
        elements.urlError.classList.add('hidden');
        return true;
    } else {
        elements.urlInput.classList.remove('valid');
        elements.urlInput.classList.add('invalid');
        elements.urlStatus.classList.remove('valid');
        elements.urlStatus.classList.add('invalid');
        elements.urlError.classList.remove('hidden');
        return false;
    }
}

function updateAliasCount() {
    const value = elements.customCodeInput.value;
    const count = value.length;
    elements.aliasCount.textContent = `${count}/20`;

    elements.aliasCount.classList.remove('warning', 'limit');
    if (count >= 18) {
        elements.aliasCount.classList.add('limit');
    } else if (count >= 15) {
        elements.aliasCount.classList.add('warning');
    }
}

function validateAliasInput() {
    const value = elements.customCodeInput.value.trim();
    updateAliasCount();

    if (!value) {
        elements.customCodeInput.classList.remove('valid', 'invalid');
        elements.aliasStatus.classList.remove('valid', 'invalid', 'loading');
        elements.aliasError.classList.add('hidden');
        elements.aliasAvailability.classList.add('hidden');
        isAliasAvailable = true;
        return true;
    }

    // Check format
    const pattern = /^[a-zA-Z0-9_-]+$/;
    if (!pattern.test(value)) {
        elements.customCodeInput.classList.remove('valid');
        elements.customCodeInput.classList.add('invalid');
        elements.aliasStatus.classList.remove('valid', 'loading');
        elements.aliasStatus.classList.add('invalid');
        elements.aliasError.textContent = 'Only letters, numbers, hyphens, and underscores allowed';
        elements.aliasError.classList.remove('hidden');
        elements.aliasAvailability.classList.add('hidden');
        return false;
    }

    if (value.length < 3) {
        elements.customCodeInput.classList.remove('valid');
        elements.customCodeInput.classList.add('invalid');
        elements.aliasStatus.classList.remove('valid', 'loading');
        elements.aliasStatus.classList.add('invalid');
        elements.aliasError.textContent = 'Alias must be at least 3 characters';
        elements.aliasError.classList.remove('hidden');
        elements.aliasAvailability.classList.add('hidden');
        return false;
    }

    elements.aliasError.classList.add('hidden');

    // Check availability with debounce
    elements.aliasStatus.classList.remove('valid', 'invalid');
    elements.aliasStatus.classList.add('loading');

    clearTimeout(aliasCheckTimeout);
    aliasCheckTimeout = setTimeout(() => checkAliasAvailability(value), DEBOUNCE_DELAY);

    return true;
}

async function checkAliasAvailability(alias) {
    try {
        const response = await fetch(`${API_BASE_URL}/stats/${alias}`);

        if (response.ok) {
            // Alias exists
            isAliasAvailable = false;
            elements.customCodeInput.classList.remove('valid');
            elements.customCodeInput.classList.add('invalid');
            elements.aliasStatus.classList.remove('loading', 'valid');
            elements.aliasStatus.classList.add('invalid');
            elements.aliasAvailability.textContent = '✕ Already taken';
            elements.aliasAvailability.classList.remove('hidden', 'available');
            elements.aliasAvailability.classList.add('taken');
        } else if (response.status === 404) {
            // Alias available
            isAliasAvailable = true;
            elements.customCodeInput.classList.remove('invalid');
            elements.customCodeInput.classList.add('valid');
            elements.aliasStatus.classList.remove('loading', 'invalid');
            elements.aliasStatus.classList.add('valid');
            elements.aliasAvailability.textContent = '✓ Available';
            elements.aliasAvailability.classList.remove('hidden', 'taken');
            elements.aliasAvailability.classList.add('available');
        }
    } catch (error) {
        // Network error, assume available
        isAliasAvailable = true;
        elements.aliasStatus.classList.remove('loading', 'invalid');
        elements.aliasAvailability.classList.add('hidden');
    }
}

// ========================================
// Navigation
// ========================================
function switchSection(sectionId) {
    elements.navLinks.forEach(link => {
        const isActive = link.dataset.section === sectionId;
        link.classList.toggle('active', isActive);
        link.setAttribute('aria-selected', isActive);
    });

    elements.sections.forEach(section => {
        section.classList.toggle('active', section.id === sectionId);
    });

    hideError();
}

elements.navLinks.forEach(link => {
    link.addEventListener('click', (e) => {
        e.preventDefault();
        switchSection(link.dataset.section);
        window.location.hash = link.dataset.section;
    });
});

// ========================================
// API Functions
// ========================================
async function shortenUrl(url, customCode = null) {
    const payload = { url };
    if (customCode && customCode.trim()) {
        payload.custom_code = customCode.trim();
    }

    const response = await fetch(`${API_BASE_URL}/shorten`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to shorten URL');
    }

    return response.json();
}

async function getStats(shortCode) {
    const code = extractShortCode(shortCode);
    const response = await fetch(`${API_BASE_URL}/stats/${code}`);

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to get statistics');
    }

    return response.json();
}

async function deleteUrl(shortCode) {
    const response = await fetch(`${API_BASE_URL}/delete/${shortCode}`, {
        method: 'DELETE'
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to delete URL');
    }

    return response.json();
}

// ========================================
// Local Storage (History)
// ========================================
function getHistory() {
    try {
        const data = localStorage.getItem(STORAGE_KEY);
        return data ? JSON.parse(data) : [];
    } catch {
        return [];
    }
}

function saveToHistory(shortUrl, originalUrl, shortCode) {
    const history = getHistory();
    const filtered = history.filter(item => item.shortCode !== shortCode);

    filtered.unshift({
        shortUrl,
        originalUrl,
        shortCode,
        createdAt: new Date().toISOString()
    });

    const trimmed = filtered.slice(0, 20);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed));
    renderHistory();
}

function removeFromHistory(shortCode) {
    const history = getHistory();
    const filtered = history.filter(item => item.shortCode !== shortCode);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(filtered));
    renderHistory();
}

function clearHistory() {
    localStorage.removeItem(STORAGE_KEY);
    renderHistory();
}

function renderHistory() {
    const history = getHistory();

    if (history.length === 0) {
        elements.historyList.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">
                    <svg viewBox="0 0 24 24" fill="none" class="empty-svg">
                        <path d="M13.5442 10.4558C11.8385 8.75022 9.07316 8.75022 7.36753 10.4558L4.27922 13.5442C2.57359 15.2498 2.57359 18.0151 4.27922 19.7208C5.98485 21.4264 8.75022 21.4264 10.4558 19.7208L11.6569 18.5196" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                        <path d="M10.4558 13.5442C12.1615 15.2498 14.9268 15.2498 16.6325 13.5442L19.7208 10.4558C21.4264 8.75022 21.4264 5.98485 19.7208 4.27922C18.0151 2.57359 15.2498 2.57359 13.5442 4.27922L12.3431 5.48039" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                </div>
                <p class="empty-text">No links yet</p>
                <p class="empty-hint">Your shortened links will appear here once you create them</p>
                <button class="btn btn-primary empty-cta" onclick="switchSection('shorten')">
                    Create Your First Link
                </button>
            </div>
        `;
        return;
    }

    elements.historyList.innerHTML = history.map(item => `
        <div class="history-item" data-code="${item.shortCode}">
            <div class="history-icon">🔗</div>
            <div class="history-content">
                <div class="history-short">${item.shortUrl}</div>
                <div class="history-original">${truncateUrl(item.originalUrl)}</div>
                <div class="history-time">Created ${formatRelativeTime(item.createdAt)}</div>
            </div>
            <div class="history-actions">
                <button class="btn btn-icon copy-btn" 
                        aria-label="Copy short link" 
                        data-tooltip="Copy"
                        data-url="${item.shortUrl}">
                    <svg viewBox="0 0 24 24" fill="none">
                        <rect x="9" y="9" width="13" height="13" rx="2" stroke="currentColor" stroke-width="2"/>
                        <path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1" stroke="currentColor" stroke-width="2"/>
                    </svg>
                </button>
                <button class="btn btn-icon stats-btn" 
                        aria-label="View analytics for this link"
                        data-tooltip="Analytics"
                        data-code="${item.shortCode}">
                    <svg viewBox="0 0 24 24" fill="none">
                        <path d="M18 20V10M12 20V4M6 20v-6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                </button>
                <button class="btn btn-icon delete-btn" 
                        aria-label="Delete this link"
                        data-tooltip="Delete"
                        data-code="${item.shortCode}">
                    <svg viewBox="0 0 24 24" fill="none">
                        <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                </button>
            </div>
        </div>
    `).join('');

    // Add event listeners
    document.querySelectorAll('.history-item .copy-btn').forEach(btn => {
        btn.addEventListener('click', () => copyToClipboard(btn.dataset.url));
    });

    document.querySelectorAll('.history-item .stats-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            elements.statsCodeInput.value = btn.dataset.code;
            switchSection('stats');
            elements.statsForm.dispatchEvent(new Event('submit'));
        });
    });

    document.querySelectorAll('.history-item .delete-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const code = btn.dataset.code;
            try {
                await deleteUrl(code);
                removeFromHistory(code);
                showToast('Link deleted successfully');
            } catch (error) {
                removeFromHistory(code);
                showToast('Removed from history');
            }
        });
    });
}

// ========================================
// Clipboard
// ========================================
async function copyToClipboard(text) {
    try {
        await navigator.clipboard.writeText(text);
        showToast('Link copied to clipboard!');
    } catch (err) {
        const textarea = document.createElement('textarea');
        textarea.value = text;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        showToast('Link copied to clipboard!');
    }
}

// ========================================
// Form Handlers
// ========================================

// URL Input Validation
elements.urlInput.addEventListener('input', validateUrlInput);
elements.urlInput.addEventListener('blur', validateUrlInput);

// Alias Input Validation
elements.customCodeInput.addEventListener('input', validateAliasInput);
elements.customCodeInput.addEventListener('blur', validateAliasInput);

// Shorten Form Submit
elements.shortenForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideError();

    // Validate URL
    if (!validateUrlInput()) {
        elements.urlInput.focus();
        return;
    }

    // Check alias availability
    const alias = elements.customCodeInput.value.trim();
    if (alias && !isAliasAvailable) {
        showError('This custom alias is already taken. Please choose another.');
        elements.customCodeInput.focus();
        return;
    }

    // Show loading state
    elements.submitBtn.classList.add('loading');
    elements.submitBtn.disabled = true;

    try {
        const url = elements.urlInput.value.trim();
        const result = await shortenUrl(url, alias);

        // Update result card
        currentShortCode = result.short_code;
        elements.resultUrl.href = result.short_url;
        elements.resultUrl.textContent = result.short_url;
        elements.resultOriginal.textContent = `Original: ${truncateUrl(result.original_url, 60)}`;

        // Show result card with animation
        elements.resultCard.classList.remove('hidden');

        // Save to history
        saveToHistory(result.short_url, result.original_url, result.short_code);

        // Clear form
        elements.urlInput.value = '';
        elements.customCodeInput.value = '';
        elements.urlInput.classList.remove('valid', 'invalid');
        elements.urlStatus.classList.remove('valid', 'invalid');
        elements.customCodeInput.classList.remove('valid', 'invalid');
        elements.aliasStatus.classList.remove('valid', 'invalid', 'loading');
        elements.aliasAvailability.classList.add('hidden');
        elements.aliasCount.textContent = '0/20';

        // Celebrate!
        createConfetti();
        showToast('Link created successfully!');

    } catch (error) {
        if (error.message.includes('already taken') || error.message.includes('already exists')) {
            showError('This custom alias is already taken. Please choose another.');
        } else {
            showError(error.message || 'Unable to create short link. Please try again.');
        }
    } finally {
        elements.submitBtn.classList.remove('loading');
        elements.submitBtn.disabled = false;
    }
});

// Copy button in result card
elements.copyBtn.addEventListener('click', () => {
    copyToClipboard(elements.resultUrl.textContent);

    // Show check icon temporarily
    elements.copyBtn.classList.add('copied');
    setTimeout(() => {
        elements.copyBtn.classList.remove('copied');
    }, 2000);
});

// Create another button
elements.createAnotherBtn.addEventListener('click', () => {
    elements.resultCard.classList.add('hidden');
    elements.urlInput.focus();
});

// View stats button
elements.viewStatsBtn.addEventListener('click', () => {
    if (currentShortCode) {
        elements.statsCodeInput.value = currentShortCode;
        switchSection('stats');
        window.location.hash = 'stats';
        elements.statsForm.dispatchEvent(new Event('submit'));
    }
});

// Stats Form Submit
elements.statsForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const code = elements.statsCodeInput.value.trim();
    if (!code) return;

    elements.statsSubmitBtn.classList.add('loading');
    elements.statsSubmitBtn.disabled = true;

    try {
        const stats = await getStats(code);

        // Update stats display
        elements.statClicks.textContent = stats.click_count.toLocaleString();
        elements.statCreated.textContent = formatRelativeTime(stats.created_at);
        elements.statLastClick.textContent = stats.last_accessed ? formatRelativeTime(stats.last_accessed) : 'Never';
        elements.statCode.textContent = stats.short_code;
        elements.statOriginal.href = stats.original_url;
        elements.statOriginal.textContent = truncateUrl(stats.original_url, 40);

        // Show stats, hide empty state
        elements.statsEmpty.classList.add('hidden');
        elements.statsResult.classList.remove('hidden');

    } catch (error) {
        showToast(error.message, 'error');
        elements.statsResult.classList.add('hidden');
        elements.statsEmpty.classList.remove('hidden');
    } finally {
        elements.statsSubmitBtn.classList.remove('loading');
        elements.statsSubmitBtn.disabled = false;
    }
});

// Clear history button
elements.clearHistoryBtn.addEventListener('click', () => {
    if (confirm('Are you sure you want to clear all history?')) {
        clearHistory();
        showToast('History cleared');
    }
});

// ========================================
// Initialize
// ========================================
document.addEventListener('DOMContentLoaded', () => {
    renderHistory();

    // Handle hash navigation
    const hash = window.location.hash.replace('#', '');
    if (hash && ['shorten', 'stats', 'history'].includes(hash)) {
        switchSection(hash);
    }
});

// Handle browser back/forward
window.addEventListener('hashchange', () => {
    const hash = window.location.hash.replace('#', '');
    if (hash && ['shorten', 'stats', 'history'].includes(hash)) {
        switchSection(hash);
    }
});

// Make switchSection available globally for the empty state CTA
window.switchSection = switchSection;
