/**
 * NORA - Frontend Application Logic
 * Handles UI interactions and backend communication
 */

// Backend API URL
const API_URL = 'http://127.0.0.1:8000';

// State
let selectedFolderPath = null;
let isIndexing = false;
let processedFiles = [];
let lastProcessedCount = 0;

// DOM Elements
const elements = {
    // Window controls
    minimizeBtn: document.getElementById('minimizeBtn'),
    maximizeBtn: document.getElementById('maximizeBtn'),
    closeBtn: document.getElementById('closeBtn'),

    // Navigation
    navItems: document.querySelectorAll('.nav-item'),
    views: document.querySelectorAll('.view'),

    // Index view
    folderSelector: document.getElementById('folderSelector'),
    selectedPath: document.getElementById('selectedPath'),
    startIndexBtn: document.getElementById('startIndexBtn'),
    progressSection: document.getElementById('progressSection'),
    progressText: document.getElementById('progressText'),
    progressFill: document.getElementById('progressFill'),
    currentFile: document.getElementById('currentFile'),
    successCard: document.getElementById('successCard'),
    successMessage: document.getElementById('successMessage'),

    // Enhanced Progress Stats
    processedCount: document.getElementById('processedCount'),
    remainingCount: document.getElementById('remainingCount'),
    embeddedCount: document.getElementById('embeddedCount'),
    timeEstimate: document.getElementById('timeEstimate'),
    quoteText: document.getElementById('quoteText'),

    // Activity Log
    activityLog: document.getElementById('activityLog'),
    logCount: document.getElementById('logCount'),
    logEntries: document.getElementById('logEntries'),

    // Search view
    searchInput: document.getElementById('searchInput'),
    searchBtn: document.getElementById('searchBtn'),
    emptyState: document.getElementById('emptyState'),
    resultsList: document.getElementById('resultsList'),
    loadingState: document.getElementById('loadingState'),

    // Voice/Image Search
    voiceBtn: document.getElementById('voiceBtn'),
    imageUploadBtn: document.getElementById('imageUploadBtn'),
    imageFileInput: document.getElementById('imageFileInput'),
    attachmentPreview: document.getElementById('attachmentPreview'),
    previewImage: document.getElementById('previewImage'),
    attachmentName: document.getElementById('attachmentName'),
    removeAttachment: document.getElementById('removeAttachment'),
    recordingIndicator: document.getElementById('recordingIndicator'),
    smartSearchToggle: document.getElementById('smartSearchToggle'),
    folderFilter: document.getElementById('folderFilter'),
    filterInfo: document.getElementById('filterInfo'),
    filterType: document.getElementById('filterType'),

    // Files view
    changeBanner: document.getElementById('changeBanner'),
    changeMessage: document.getElementById('changeMessage'),
    updateChangesBtn: document.getElementById('updateChangesBtn'),
    selectAllFiles: document.getElementById('selectAllFiles'),
    refreshTreeBtn: document.getElementById('refreshTreeBtn'),
    updateSelectedBtn: document.getElementById('updateSelectedBtn'),
    fileTreeContainer: document.getElementById('fileTreeContainer'),
    fileTreeEmpty: document.getElementById('fileTreeEmpty'),
    fileTree: document.getElementById('fileTree'),

    // Settings
    clearDbBtn: document.getElementById('clearDbBtn'),
    refreshFilesBtn: document.getElementById('refreshFilesBtn'),
    totalStorage: document.getElementById('totalStorage'),
    storageCards: document.getElementById('storageCards'),
    fileListContainer: document.getElementById('fileListContainer'),
    fileListEmpty: document.getElementById('fileListEmpty'),
    fileList: document.getElementById('fileList'),
    fileSearchInput: document.getElementById('fileSearchInput'),
    fileSearchClear: document.getElementById('fileSearchClear'),
    settingsFileCount: document.getElementById('settingsFileCount'),

    // Stats
    docCount: document.getElementById('docCount')
};

// State for Files view
let fileTreeData = null;
let selectedFiles = new Set();
let detectedChanges = null;

// State for Voice Recording
let mediaRecorder = null;
let audioChunks = [];
let isRecording = false;

// State for Image Search
let selectedImageFile = null;

// State for Indexing Timing
let indexingStartTime = null;
let quoteInterval = null;
let currentQuoteIndex = 0;

// Engaging quotes for indexing
const indexingQuotes = [
    { icon: '🚀', text: 'Teaching AI to read your documents...' },
    { icon: '🧠', text: 'Neural networks are warming up!' },
    { icon: '⚡', text: 'Converting text to mathematical magic...' },
    { icon: '🔮', text: 'Creating searchable knowledge from your files...' },
    { icon: '📚', text: 'Building your personal AI library...' },
    { icon: '🎯', text: 'Extracting semantic meaning from every word...' },
    { icon: '💎', text: 'Transforming documents into gems of knowledge...' },
    { icon: '🌟', text: 'Almost there! The AI is doing great work...' },
    { icon: '🤖', text: 'Robots are reading faster than ever!' },
    { icon: '📊', text: 'Creating embeddings at light speed...' },
    { icon: '🔥', text: 'Your files are getting the VIP treatment!' },
    { icon: '✨', text: 'Sprinkling some AI magic on your documents...' },
    { icon: '🎪', text: 'Making your files searchable in style...' },
    { icon: '🏎️', text: 'Full speed ahead! Embedding engine engaged...' },
    { icon: '🌈', text: 'Creating beautiful vector representations...' }
];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    console.log('[NORA] Application initialized');
    initWindowControls();
    initNavigation();
    initIndexing();
    initSearch();
    initFiles();
    initSettings();
    updateStats();
});

// Window Controls
function initWindowControls() {
    elements.minimizeBtn.addEventListener('click', () => {
        window.electronAPI.windowMinimize();
    });

    elements.maximizeBtn.addEventListener('click', () => {
        window.electronAPI.windowMaximize();
    });

    elements.closeBtn.addEventListener('click', () => {
        window.electronAPI.windowClose();
    });
}

// Navigation
function initNavigation() {
    elements.navItems.forEach(item => {
        item.addEventListener('click', () => {
            const viewName = item.dataset.view;
            switchView(viewName);
        });
    });
}

function switchView(viewName) {
    // Update nav items
    elements.navItems.forEach(item => {
        item.classList.toggle('active', item.dataset.view === viewName);
    });

    // Update views
    elements.views.forEach(view => {
        view.classList.toggle('active', view.id === `${viewName}View`);
    });

    // Refresh stats when switching to settings
    if (viewName === 'settings') {
        updateStats();
        loadSettingsData();
    }

    // Load file tree when switching to files view
    if (viewName === 'files') {
        loadFileTree();
    }

    // Refresh folder list when switching to search view
    if (viewName === 'search') {
        loadIndexedFolders();
    }
}

// Indexing
function initIndexing() {
    elements.folderSelector.addEventListener('click', selectFolder);
    elements.startIndexBtn.addEventListener('click', startIndexing);
}

async function selectFolder() {
    console.log('[NORA] Opening folder selector...');
    const folderPath = await window.electronAPI.selectFolder();

    if (folderPath) {
        console.log('[NORA] Folder selected:', folderPath);
        selectedFolderPath = folderPath;
        elements.selectedPath.textContent = folderPath;
        elements.folderSelector.classList.add('selected');
        elements.startIndexBtn.disabled = false;
    } else {
        console.log('[NORA] Folder selection cancelled');
    }
}

async function startIndexing() {
    if (!selectedFolderPath || isIndexing) return;

    console.log('[NORA] Starting indexing for:', selectedFolderPath);
    isIndexing = true;
    processedFiles = [];
    lastProcessedCount = 0;
    indexingStartTime = Date.now();

    // Clear previous log entries
    elements.logEntries.innerHTML = '';
    elements.logCount.textContent = '0 files processed';

    // Show progress section, hide success
    elements.progressSection.classList.remove('hidden');
    elements.successCard.classList.add('hidden');
    elements.startIndexBtn.disabled = true;

    // Reset progress
    elements.progressFill.style.width = '0%';
    elements.progressText.textContent = 'Starting...';
    elements.currentFile.textContent = 'Discovering files...';

    // Reset enhanced stats
    elements.processedCount.textContent = '0';
    elements.remainingCount.textContent = '0';
    elements.embeddedCount.textContent = '0';
    elements.timeEstimate.textContent = '--';

    // Start quote rotation
    currentQuoteIndex = Math.floor(Math.random() * indexingQuotes.length);
    updateQuote();
    quoteInterval = setInterval(() => {
        currentQuoteIndex = (currentQuoteIndex + 1) % indexingQuotes.length;
        updateQuote();
    }, 3000);

    // Add initial log entry
    addLogEntry('Starting indexing...', 'processing', 'Scanning folder for documents');

    try {
        console.log('[NORA] Sending index request to backend...');

        // Start indexing
        const response = await fetch(`${API_URL}/index`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ folder_path: selectedFolderPath })
        });

        if (!response.ok) {
            const error = await response.text();
            console.error('[NORA] Index request failed:', error);
            throw new Error(`Failed to start indexing: ${error}`);
        }

        const result = await response.json();
        console.log('[NORA] Index started:', result);

        addLogEntry('Index request sent', 'success', 'Backend processing started');

        // Poll for progress
        pollProgress();

    } catch (error) {
        console.error('[NORA] Indexing error:', error);
        elements.currentFile.textContent = `Error: ${error.message}`;
        addLogEntry('Indexing failed', 'error', error.message);
        isIndexing = false;
        elements.startIndexBtn.disabled = false;
        if (quoteInterval) clearInterval(quoteInterval);
    }
}

function updateQuote() {
    const quote = indexingQuotes[currentQuoteIndex];
    const quoteIcon = document.querySelector('.quote-icon');
    const quoteText = elements.quoteText;
    if (quoteIcon) quoteIcon.textContent = quote.icon;
    if (quoteText) quoteText.textContent = quote.text;
}

async function pollProgress() {
    try {
        const response = await fetch(`${API_URL}/index/status`);
        const data = await response.json();

        const { status, total_files, processed_files, current_file } = data;

        console.log(`[NORA] Progress: ${processed_files}/${total_files} - Status: ${status}`);

        // Update UI
        if (total_files > 0) {
            const percentage = (processed_files / total_files) * 100;
            const remaining = total_files - processed_files;

            elements.progressFill.style.width = `${percentage}%`;
            elements.progressText.textContent = `${processed_files} / ${total_files} files`;
            elements.logCount.textContent = `${processed_files} files processed`;

            // Update enhanced stats
            elements.processedCount.textContent = processed_files;
            elements.remainingCount.textContent = remaining;
            elements.embeddedCount.textContent = processed_files; // Same as processed for now

            // Calculate time estimate
            if (processed_files > 0 && indexingStartTime) {
                const elapsedMs = Date.now() - indexingStartTime;
                const msPerFile = elapsedMs / processed_files;
                const remainingMs = msPerFile * remaining;

                if (remaining > 0) {
                    const remainingSec = Math.ceil(remainingMs / 1000);
                    if (remainingSec < 60) {
                        elements.timeEstimate.textContent = `~${remainingSec}s`;
                    } else {
                        const mins = Math.ceil(remainingSec / 60);
                        elements.timeEstimate.textContent = `~${mins}m`;
                    }
                } else {
                    elements.timeEstimate.textContent = 'Done!';
                }
            }
        }

        // Update current file display
        if (current_file) {
            const fileName = current_file.split('\\').pop().split('/').pop();
            elements.currentFile.textContent = `Processing: ${fileName}`;

            // Add log entry for new files
            if (processed_files > lastProcessedCount) {
                const newFilesCount = processed_files - lastProcessedCount;
                console.log(`[NORA] Processed ${newFilesCount} new file(s)`);

                // Add entry for the current file being processed
                const fileType = getFileType(fileName);
                addLogEntry(fileName, 'success', `${fileType} • Indexed successfully`);

                lastProcessedCount = processed_files;
            }
        }

        if (status === 'running') {
            // Continue polling
            setTimeout(pollProgress, 500);
        } else {
            // Indexing complete - check for errors
            console.log('[NORA] Indexing complete!');
            await checkForErrors();
            indexingComplete(processed_files);
        }

    } catch (error) {
        console.error('[NORA] Progress poll error:', error);
        addLogEntry('Connection error', 'error', error.message);
        setTimeout(pollProgress, 1000);
    }
}

async function checkForErrors() {
    try {
        const response = await fetch(`${API_URL}/index/status`);
        const data = await response.json();

        if (data.errors && data.errors.length > 0) {
            console.warn('[NORA] Indexing completed with errors:', data.errors);

            data.errors.forEach(err => {
                const fileName = err.file.split('\\').pop().split('/').pop();
                console.error(`[NORA] Error processing ${fileName}:`, err.error);
                addLogEntry(fileName, 'error', err.error);
            });
        }
    } catch (e) {
        console.error('[NORA] Error checking for indexing errors:', e);
    }
}

function getFileType(fileName) {
    const ext = fileName.split('.').pop().toLowerCase();
    const types = {
        'pdf': 'PDF Document',
        'docx': 'Word Document',
        'doc': 'Word Document',
        'txt': 'Text File',
        'md': 'Markdown',
        'png': 'Image (PNG)',
        'jpg': 'Image (JPG)',
        'jpeg': 'Image (JPEG)',
        'bmp': 'Image (BMP)',
        'tiff': 'Image (TIFF)'
    };
    return types[ext] || ext.toUpperCase();
}

function addLogEntry(fileName, status, meta) {
    const entry = document.createElement('div');
    entry.className = 'log-entry';

    const iconSymbol = status === 'success' ? '✓' : status === 'error' ? '✕' : '⋯';

    entry.innerHTML = `
        <div class="log-icon ${status}">${iconSymbol}</div>
        <div class="log-details">
            <div class="log-filename">${escapeHtml(fileName)}</div>
            <div class="log-meta">${escapeHtml(meta)}</div>
            ${status === 'error' ? `<div class="log-error-msg">Check console for details</div>` : ''}
        </div>
    `;

    // Add to top of log
    elements.logEntries.insertBefore(entry, elements.logEntries.firstChild);

    // Keep only last 50 entries
    while (elements.logEntries.children.length > 50) {
        elements.logEntries.removeChild(elements.logEntries.lastChild);
    }
}

function indexingComplete(fileCount) {
    isIndexing = false;
    elements.startIndexBtn.disabled = false;

    // Stop quote rotation
    if (quoteInterval) {
        clearInterval(quoteInterval);
        quoteInterval = null;
    }

    // Update progress to 100%
    elements.progressFill.style.width = '100%';
    elements.currentFile.textContent = 'Complete!';
    elements.timeEstimate.textContent = 'Done!';

    // Calculate and show elapsed time
    let elapsedMessage = '';
    if (indexingStartTime) {
        const elapsedMs = Date.now() - indexingStartTime;
        const elapsedSec = Math.floor(elapsedMs / 1000);
        if (elapsedSec < 60) {
            elapsedMessage = ` in ${elapsedSec}s`;
        } else {
            const mins = Math.floor(elapsedSec / 60);
            const secs = elapsedSec % 60;
            elapsedMessage = ` in ${mins}m ${secs}s`;
        }
    }

    // Update quote to completion message
    const quoteIcon = document.querySelector('.quote-icon');
    if (quoteIcon) quoteIcon.textContent = '🎉';
    if (elements.quoteText) elements.quoteText.textContent = `All done! ${fileCount} files processed${elapsedMessage}!`;

    console.log(`[NORA] Indexing finished! Total files: ${fileCount}${elapsedMessage}`);
    addLogEntry('Indexing Complete', 'success', `${fileCount} documents indexed${elapsedMessage}`);

    // Show success card
    elements.successCard.classList.remove('hidden');
    elements.successMessage.textContent = `Successfully indexed ${fileCount} documents${elapsedMessage}`;

    // Update stats
    updateStats();
}

// Search
function initSearch() {
    elements.searchBtn.addEventListener('click', performSearch);
    elements.searchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            performSearch();
        }
    });

    // Voice Recording
    elements.voiceBtn.addEventListener('click', toggleVoiceRecording);

    // Image Upload
    elements.imageUploadBtn.addEventListener('click', () => {
        elements.imageFileInput.click();
    });
    elements.imageFileInput.addEventListener('change', handleImageSelect);
    elements.removeAttachment.addEventListener('click', clearAttachment);

    // Load indexed folders for filter
    loadIndexedFolders();
}

async function loadIndexedFolders() {
    try {
        const response = await fetch(`${API_URL}/files/folders`);
        const data = await response.json();

        const folders = data.folders || [];
        console.log('[NORA] Loaded indexed folders:', folders.length);

        // Clear existing options except "All Folders"
        elements.folderFilter.innerHTML = '<option value="all">All Folders</option>';

        // Add folder options
        folders.forEach(folder => {
            const option = document.createElement('option');
            option.value = folder;
            // Show just the folder name, not full path
            const folderName = folder.split('\\').pop().split('/').pop();
            option.textContent = folderName || folder;
            option.title = folder; // Full path on hover
            elements.folderFilter.appendChild(option);
        });
    } catch (error) {
        console.error('[NORA] Error loading indexed folders:', error);
    }
}

async function performSearch() {
    const query = elements.searchInput.value.trim();

    // If there's an attached image, do image search
    if (selectedImageFile) {
        await performImageSearch();
        return;
    }

    if (!query) return;

    console.log('[NORA] Searching for:', query);

    const useSmartSearch = elements.smartSearchToggle.checked;

    // Show loading
    elements.emptyState.classList.add('hidden');
    elements.resultsList.classList.add('hidden');
    elements.loadingState.classList.remove('hidden');
    elements.filterInfo.classList.add('hidden');

    try {
        let response, results, detectedFilter;

        // Get selected folder filter
        const selectedFolder = elements.folderFilter.value;
        const folderPath = selectedFolder !== 'all' ? selectedFolder : null;

        if (useSmartSearch) {
            // Use smart search endpoint
            const searchBody = { query, top_k: 10 };
            if (folderPath) searchBody.folder_path = folderPath;

            response = await fetch(`${API_URL}/search/smart`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(searchBody)
            });

            const data = await response.json();
            results = data.results || [];
            detectedFilter = data.detected_filter;

            console.log('[NORA] Smart search - detected filter:', detectedFilter);

            // Show detected filter if any with nicer labels
            if (detectedFilter) {
                elements.filterInfo.classList.remove('hidden');
                const filterLabels = {
                    'image': 'Images',
                    'audio': 'Audio files',
                    'document': 'Documents',
                    'pdf': 'PDF files',
                    'docx': 'Word documents',
                    'pptx': 'PowerPoint files',
                    'xlsx': 'Excel files',
                    'txt': 'Text files',
                    'md': 'Markdown files'
                };
                elements.filterType.textContent = filterLabels[detectedFilter] || detectedFilter;
            }
        } else {
            // Use regular search endpoint
            const searchBody = { query, top_k: 5 };
            if (folderPath) searchBody.folder_path = folderPath;

            response = await fetch(`${API_URL}/search`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(searchBody)
            });
            results = await response.json();
        }

        console.log('[NORA] Search results:', results.length, 'documents found');

        // Hide loading
        elements.loadingState.classList.add('hidden');

        if (results.length === 0) {
            console.log('[NORA] No results found');
            elements.emptyState.classList.remove('hidden');
            elements.emptyState.querySelector('h3').textContent = 'No Results Found';
            elements.emptyState.querySelector('p').textContent = 'Try a different search query';
        } else {
            displayResults(results, detectedFilter);
        }

    } catch (error) {
        console.error('[NORA] Search error:', error);
        elements.loadingState.classList.add('hidden');
        elements.emptyState.classList.remove('hidden');
        elements.emptyState.querySelector('h3').textContent = 'Search Error';
        elements.emptyState.querySelector('p').textContent = error.message;
    }
}

function displayResults(results, detectedFilter = null) {
    elements.resultsList.innerHTML = '';

    // Different thresholds based on file type
    // Images and audio: 15% (CLIP cross-modal matching is harder)
    // Documents/text: 20% (reduced from 40% for better coverage)
    const lowThresholdTypes = ['image', 'audio'];
    const isLowThreshold = detectedFilter && lowThresholdTypes.includes(detectedFilter);
    const MIN_SCORE_THRESHOLD = isLowThreshold ? 0.15 : 0.20;
    const thresholdPercent = Math.round(MIN_SCORE_THRESHOLD * 100);

    const filteredResults = results.filter(r => r.score >= MIN_SCORE_THRESHOLD);

    if (filteredResults.length === 0) {
        console.log(`[NORA] No results above ${thresholdPercent}% threshold`);
        elements.emptyState.classList.remove('hidden');
        elements.emptyState.querySelector('h3').textContent = 'No Strong Matches';
        elements.emptyState.querySelector('p').textContent = `No results found above ${thresholdPercent}% relevance. Try a different query.`;
        return;
    }

    console.log(`[NORA] Showing ${filteredResults.length} of ${results.length} results (${thresholdPercent}%+ match)`);

    filteredResults.forEach((result, index) => {
        const card = document.createElement('div');
        card.className = 'result-card';

        const fileName = result.source.split('\\').pop().split('/').pop();
        const scorePercent = Math.round(result.score * 100);

        console.log(`[NORA] Result ${index + 1}: ${fileName} (${scorePercent}% match)`);

        let imagePreviewHtml = '';
        if (result.file_type === 'image' || fileName.match(/\.(jpg|jpeg|png|gif|bmp|webp)$/i)) {
            // Use file:/// protocol to render the local file directly
            const safePath = result.source.replace(/\\/g, '/');
            imagePreviewHtml = `
                <div class="result-image-preview" style="margin-bottom: 12px; margin-top: 8px;">
                    <img src="file:///${safePath}" alt="${escapeHtml(fileName)}" style="max-height: 250px; max-width: 100%; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.3);" />
                </div>
            `;
        }

        card.innerHTML = `
            <div class="result-header">
                <div class="result-source">
                    <span class="result-type">${result.file_type}</span>
                    <span class="result-filename">${fileName}</span>
                </div>
                <span class="result-score">${scorePercent}% match</span>
            </div>
            <div class="result-content">
                ${imagePreviewHtml}
                ${escapeHtml(result.content)}
            </div>
            <div class="result-actions">
                <button class="result-open-btn" data-path="${escapeHtml(result.source)}">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
                        <polyline points="15 3 21 3 21 9" />
                        <line x1="10" y1="14" x2="21" y2="3" />
                    </svg>
                    Open File
                </button>
                <button class="result-open-btn" data-path="${escapeHtml(result.source)}" data-reveal="true">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
                    </svg>
                    Show in Folder
                </button>
            </div>
        `;

        // Add click handlers for open buttons
        card.querySelectorAll('.result-open-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const path = btn.dataset.path;
                const reveal = btn.dataset.reveal === 'true';
                openFile(path, reveal);
            });
        });

        elements.resultsList.appendChild(card);
    });

    elements.resultsList.classList.remove('hidden');
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ===== Voice Recording =====

async function toggleVoiceRecording() {
    if (isRecording) {
        stopRecording();
    } else {
        await startRecording();
    }
}

async function startRecording() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

        mediaRecorder = new MediaRecorder(stream);
        audioChunks = [];

        mediaRecorder.ondataavailable = (e) => {
            audioChunks.push(e.data);
        };

        mediaRecorder.onstop = () => {
            const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
            sendVoiceQuery(audioBlob);

            // Stop all tracks
            stream.getTracks().forEach(track => track.stop());
        };

        mediaRecorder.start();
        isRecording = true;

        elements.voiceBtn.classList.add('recording');
        elements.recordingIndicator.classList.remove('hidden');

        console.log('[NORA] Voice recording started');

    } catch (error) {
        console.error('[NORA] Microphone access error:', error);
        alert('Could not access microphone. Please allow microphone access.');
    }
}

function stopRecording() {
    if (mediaRecorder && isRecording) {
        mediaRecorder.stop();
        isRecording = false;

        elements.voiceBtn.classList.remove('recording');
        elements.recordingIndicator.classList.add('hidden');

        console.log('[NORA] Voice recording stopped');
    }
}

async function sendVoiceQuery(audioBlob) {
    console.log('[NORA] Sending voice query for transcription...');

    // Show loading
    elements.emptyState.classList.add('hidden');
    elements.resultsList.classList.add('hidden');
    elements.loadingState.classList.remove('hidden');

    try {
        // Create form data with the audio file
        const formData = new FormData();
        formData.append('audio', audioBlob, 'recording.webm');

        // Send to backend for transcription and search
        const response = await fetch(`${API_URL}/search/voice`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        console.log('[NORA] Transcription:', data.transcription);

        // Update search input with the transcription
        if (data.transcription) {
            elements.searchInput.value = data.transcription;
        }

        const results = data.results || [];
        console.log('[NORA] Voice search results:', results.length, 'documents found');

        elements.loadingState.classList.add('hidden');

        if (results.length === 0) {
            elements.emptyState.classList.remove('hidden');
            elements.emptyState.querySelector('h3').textContent = 'No Results Found';
            elements.emptyState.querySelector('p').textContent = data.transcription
                ? `Searched for: "${data.transcription}"`
                : 'Could not transcribe audio';
        } else {
            displayResults(results);
        }

    } catch (error) {
        console.error('[NORA] Voice search error:', error);
        elements.loadingState.classList.add('hidden');
        elements.emptyState.classList.remove('hidden');
        elements.emptyState.querySelector('h3').textContent = 'Voice Search Error';
        elements.emptyState.querySelector('p').textContent = error.message;
    }
}

// ===== Image Upload =====

function handleImageSelect(e) {
    const file = e.target.files[0];
    if (!file) return;

    console.log('[NORA] Image selected:', file.name);

    selectedImageFile = file;

    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
        elements.previewImage.src = e.target.result;
        elements.attachmentName.textContent = file.name;
        elements.attachmentPreview.classList.remove('hidden');
    };
    reader.readAsDataURL(file);

    // Update placeholder
    elements.searchInput.placeholder = 'Describe what you want to find in similar images...';
}

function clearAttachment() {
    selectedImageFile = null;
    elements.attachmentPreview.classList.add('hidden');
    elements.imageFileInput.value = '';
    elements.searchInput.placeholder = "Try: 'show me cat images' or 'audio files about music'...";
    console.log('[NORA] Attachment cleared');
}

async function performImageSearch() {
    if (!selectedImageFile) return;

    console.log('[NORA] Performing image search with:', selectedImageFile.name);

    // Show loading
    elements.emptyState.classList.add('hidden');
    elements.resultsList.classList.add('hidden');
    elements.loadingState.classList.remove('hidden');
    elements.filterInfo.classList.add('hidden');

    try {
        // Create form data with the image file
        const formData = new FormData();
        formData.append('image', selectedImageFile);

        // Send to backend for CLIP-based image search
        const response = await fetch(`${API_URL}/search/image`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        const results = data.results || [];
        console.log('[NORA] Image search results:', results.length, 'similar images found');

        // Show filter info
        elements.filterInfo.classList.remove('hidden');
        elements.filterType.textContent = 'similar images';

        elements.loadingState.classList.add('hidden');

        if (results.length === 0) {
            elements.emptyState.classList.remove('hidden');
            elements.emptyState.querySelector('h3').textContent = 'No Similar Images Found';
            elements.emptyState.querySelector('p').textContent = 'No visually similar images in your indexed documents';
        } else {
            displayResults(results, 'image');  // Use 15% threshold for image search
        }

        // Clear the attachment after search
        clearAttachment();

    } catch (error) {
        console.error('[NORA] Image search error:', error);
        elements.loadingState.classList.add('hidden');
        elements.emptyState.classList.remove('hidden');
        elements.emptyState.querySelector('h3').textContent = 'Image Search Error';
        elements.emptyState.querySelector('p').textContent = error.message;
    }
}

// Settings - State for file list
let allSettingsFiles = [];

// Settings
function initSettings() {
    elements.clearDbBtn.addEventListener('click', clearDatabase);
    elements.refreshFilesBtn.addEventListener('click', loadSettingsData);

    // File search functionality
    elements.fileSearchInput.addEventListener('input', filterFiles);
    elements.fileSearchClear.addEventListener('click', () => {
        elements.fileSearchInput.value = '';
        elements.fileSearchClear.classList.add('hidden');
        renderFileList(allSettingsFiles);
    });
}

function filterFiles() {
    const query = elements.fileSearchInput.value.toLowerCase().trim();

    if (query) {
        elements.fileSearchClear.classList.remove('hidden');
        const filtered = allSettingsFiles.filter(file =>
            file.file_name.toLowerCase().includes(query) ||
            file.file_type.toLowerCase().includes(query)
        );
        renderFileList(filtered);
    } else {
        elements.fileSearchClear.classList.add('hidden');
        renderFileList(allSettingsFiles);
    }
}

async function clearDatabase() {
    if (!confirm('Are you sure you want to clear all indexed documents? This cannot be undone.')) {
        return;
    }

    console.log('[NORA] Clearing database...');

    try {
        await fetch(`${API_URL}/clear`, { method: 'DELETE' });
        console.log('[NORA] Database cleared successfully');
        await loadSettingsData();
        updateStats();
        alert('Database cleared successfully');
    } catch (error) {
        console.error('[NORA] Clear error:', error);
        alert('Failed to clear database');
    }
}

async function updateStats() {
    try {
        const response = await fetch(`${API_URL}/stats`);
        const stats = await response.json();

        console.log('[NORA] Stats updated:', stats);

        elements.docCount.textContent = stats.total_documents;

    } catch (error) {
        console.error('[NORA] Stats error:', error);
        elements.docCount.textContent = '?';
    }
}

async function loadSettingsData() {
    console.log('[NORA] Loading settings data...');

    try {
        // Load detailed stats
        const statsResponse = await fetch(`${API_URL}/files/detailed-stats`);
        const stats = await statsResponse.json();

        // Load file list
        const filesResponse = await fetch(`${API_URL}/files/list`);
        const filesData = await filesResponse.json();

        console.log('[NORA] Settings stats:', stats);
        console.log('[NORA] Settings files:', filesData.files?.length || 0);

        // Update total storage display
        elements.totalStorage.textContent = stats.total_size_human || '0 B';

        // Render storage cards
        renderStorageCards(stats.type_breakdown || {});

        // Store files in cache for search
        allSettingsFiles = filesData.files || [];

        // Update file count
        elements.settingsFileCount.textContent = `${allSettingsFiles.length} files`;

        // Clear search and render file list
        elements.fileSearchInput.value = '';
        elements.fileSearchClear.classList.add('hidden');
        renderFileList(allSettingsFiles);

    } catch (error) {
        console.error('[NORA] Settings data error:', error);
    }
}

function renderStorageCards(typeBreakdown) {
    elements.storageCards.innerHTML = '';

    // Default types with icons and colors
    const typeConfigs = {
        'pdf': { icon: '📄', label: 'PDFs', color: '#ef4444' },
        'docx': { icon: '📝', label: 'Documents', color: '#3b82f6' },
        'txt': { icon: '📃', label: 'Text Files', color: '#22c55e' },
        'md': { icon: '📑', label: 'Markdown', color: '#8b5cf6' },
        'image': { icon: '🖼️', label: 'Images', color: '#f59e0b' },
        'audio': { icon: '🎵', label: 'Audio', color: '#ec4899' },
        'pptx': { icon: '📊', label: 'PowerPoint', color: '#f97316' },
        'xlsx': { icon: '📈', label: 'Excel', color: '#10b981' }
    };

    // Create cards for each type that has files
    for (const [type, data] of Object.entries(typeBreakdown)) {
        const config = typeConfigs[type] || { icon: '📁', label: type.toUpperCase(), color: '#6b7280' };

        const card = document.createElement('div');
        card.className = 'storage-card';
        card.style.borderLeftColor = config.color;

        card.innerHTML = `
            <div class="storage-card-icon" style="background: ${config.color}20; color: ${config.color}">
                ${config.icon}
            </div>
            <div class="storage-card-info">
                <div class="storage-card-label">${config.label}</div>
                <div class="storage-card-count">${data.count} files</div>
                <div class="storage-card-size">${data.size_human}</div>
            </div>
        `;

        elements.storageCards.appendChild(card);
    }

    // Show message if no files
    if (Object.keys(typeBreakdown).length === 0) {
        const emptyCard = document.createElement('div');
        emptyCard.className = 'storage-empty';
        emptyCard.innerHTML = '<p>No files indexed yet</p>';
        elements.storageCards.appendChild(emptyCard);
    }
}

function renderFileList(files) {
    elements.fileList.innerHTML = '';

    if (files.length === 0) {
        elements.fileListEmpty.classList.remove('hidden');
        elements.fileList.classList.add('hidden');
        return;
    }

    elements.fileListEmpty.classList.add('hidden');
    elements.fileList.classList.remove('hidden');

    files.forEach(file => {
        const item = document.createElement('div');
        item.className = 'file-item';

        const typeIcons = {
            'pdf': '📄',
            'docx': '📝',
            'txt': '📃',
            'md': '📑',
            'image': '🖼️',
            'audio': '🎵',
            'pptx': '📊',
            'xlsx': '📈'
        };

        const icon = typeIcons[file.file_type] || '📁';
        const sizeFormatted = formatFileSize(file.file_size);

        item.innerHTML = `
            <div class="file-item-icon">${icon}</div>
            <div class="file-item-info">
                <div class="file-item-name" title="${escapeHtml(file.file_path)}">${escapeHtml(file.file_name)}</div>
                <div class="file-item-meta">${file.file_type} • ${sizeFormatted}</div>
            </div>
            <div class="file-item-actions">
                <button class="file-item-open" data-path="${escapeHtml(file.file_path)}" title="Open file">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
                        <polyline points="15 3 21 3 21 9" />
                        <line x1="10" y1="14" x2="21" y2="3" />
                    </svg>
                </button>
                <button class="file-item-delete" data-path="${escapeHtml(file.file_path)}" title="Delete from index">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="3 6 5 6 21 6" />
                        <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                    </svg>
                </button>
            </div>
        `;

        // Add event listeners
        item.querySelector('.file-item-open').addEventListener('click', (e) => {
            e.stopPropagation();
            openFile(e.currentTarget.dataset.path, false);
        });

        item.querySelector('.file-item-delete').addEventListener('click', (e) => {
            e.stopPropagation();
            deleteFile(e.currentTarget.dataset.path);
        });

        elements.fileList.appendChild(item);
    });
}

async function deleteFile(filePath) {
    const fileName = filePath.split('\\').pop().split('/').pop();

    if (!confirm(`Delete "${fileName}" from the index?`)) {
        return;
    }

    console.log('[NORA] Deleting file:', filePath);

    try {
        const response = await fetch(`${API_URL}/files/delete?file_path=${encodeURIComponent(filePath)}`, {
            method: 'DELETE'
        });

        if (!response.ok) {
            throw new Error('Failed to delete file');
        }

        console.log('[NORA] File deleted successfully');

        // Refresh data
        await loadSettingsData();
        updateStats();

    } catch (error) {
        console.error('[NORA] Delete error:', error);
        alert('Failed to delete file from index');
    }
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB'];
    let i = 0;
    while (bytes >= 1024 && i < units.length - 1) {
        bytes /= 1024;
        i++;
    }
    return `${bytes.toFixed(1)} ${units[i]}`;
}

// ===== Files View =====

function initFiles() {
    elements.refreshTreeBtn.addEventListener('click', loadFileTree);
    elements.updateSelectedBtn.addEventListener('click', updateSelectedFiles);
    elements.updateChangesBtn.addEventListener('click', updateChangedFiles);
    elements.selectAllFiles.addEventListener('change', toggleSelectAll);
}

async function loadFileTree() {
    console.log('[NORA] Loading file tree...');

    try {
        const response = await fetch(`${API_URL}/files/tree`);
        const data = await response.json();

        fileTreeData = data;
        console.log('[NORA] File tree loaded:', data);

        if (data.total_files === 0) {
            elements.fileTree.classList.add('hidden');
            elements.fileTreeEmpty.classList.remove('hidden');
        } else {
            elements.fileTreeEmpty.classList.add('hidden');
            elements.fileTree.classList.remove('hidden');
            renderFileTree(data);
            checkForChanges();
        }
    } catch (error) {
        console.error('[NORA] File tree error:', error);
    }
}

function renderFileTree(data) {
    elements.fileTree.innerHTML = '';
    selectedFiles.clear();
    updateSelectedButton();

    data.folders.forEach(folder => {
        const folderEl = createFolderNode(folder);
        elements.fileTree.appendChild(folderEl);
    });
}

function createFolderNode(folder) {
    const div = document.createElement('div');
    div.className = 'tree-folder';

    const header = document.createElement('div');
    header.className = 'tree-folder-header expanded';
    header.innerHTML = `
        <svg class="tree-folder-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 18l6-6-6-6" />
        </svg>
        <span class="tree-folder-name" title="${escapeHtml(folder.path)}">${escapeHtml(folder.name || folder.path)}</span>
        <span class="tree-folder-count">${folder.file_count} files</span>
    `;

    const children = document.createElement('div');
    children.className = 'tree-folder-children';

    // Render children recursively
    renderTreeChildren(folder.children, children, folder.path);

    header.addEventListener('click', () => {
        header.classList.toggle('expanded');
        children.classList.toggle('hidden');
    });

    div.appendChild(header);
    div.appendChild(children);

    return div;
}

function renderTreeChildren(items, container, folderPath) {
    items.forEach(item => {
        if (item.type === 'directory') {
            const subFolder = createSubFolderNode(item);
            container.appendChild(subFolder);
        } else {
            const fileEl = createFileNode(item, folderPath);
            container.appendChild(fileEl);
        }
    });
}

function createSubFolderNode(folder) {
    const div = document.createElement('div');
    div.className = 'tree-folder';

    const header = document.createElement('div');
    header.className = 'tree-folder-header';
    header.innerHTML = `
        <svg class="tree-folder-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 18l6-6-6-6" />
        </svg>
        <span class="tree-folder-name">${escapeHtml(folder.name)}</span>
    `;

    const children = document.createElement('div');
    children.className = 'tree-folder-children hidden';

    if (folder.children) {
        renderTreeChildren(folder.children, children, '');
    }

    header.addEventListener('click', () => {
        header.classList.toggle('expanded');
        children.classList.toggle('hidden');
    });

    div.appendChild(header);
    div.appendChild(children);

    return div;
}

function createFileNode(file, folderPath) {
    const div = document.createElement('div');
    div.className = 'tree-file';
    div.dataset.path = file.path;

    const iconClass = getFileIconClass(file.file_type);
    const size = formatFileSize(file.size);

    div.innerHTML = `
        <input type="checkbox" class="tree-file-checkbox" data-path="${escapeHtml(file.path)}" />
        <svg class="tree-file-icon ${iconClass}" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <polyline points="14 2 14 8 20 8" />
        </svg>
        <div class="tree-file-info">
            <div class="tree-file-name">${escapeHtml(file.name)}</div>
            <div class="tree-file-meta">${file.file_type} • ${size}</div>
        </div>
        <div class="tree-file-actions">
            <button class="tree-file-btn open-btn">Open</button>
            <button class="tree-file-btn reveal-btn">Reveal</button>
        </div>
    `;

    // Checkbox handler
    const checkbox = div.querySelector('.tree-file-checkbox');
    checkbox.addEventListener('change', (e) => {
        if (e.target.checked) {
            selectedFiles.add(file.path);
        } else {
            selectedFiles.delete(file.path);
        }
        updateSelectedButton();
    });

    // Open button
    div.querySelector('.open-btn').addEventListener('click', (e) => {
        e.stopPropagation();
        openFile(file.path, false);
    });

    // Reveal button
    div.querySelector('.reveal-btn').addEventListener('click', (e) => {
        e.stopPropagation();
        openFile(file.path, true);
    });

    return div;
}

function getFileIconClass(fileType) {
    const typeMap = {
        'pdf': 'pdf',
        'docx': 'docx',
        'doc': 'docx',
        'text': 'txt',
        'image': 'image'
    };
    return typeMap[fileType] || 'txt';
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function toggleSelectAll(e) {
    const checkboxes = elements.fileTree.querySelectorAll('.tree-file-checkbox');
    checkboxes.forEach(cb => {
        cb.checked = e.target.checked;
        if (e.target.checked) {
            selectedFiles.add(cb.dataset.path);
        } else {
            selectedFiles.delete(cb.dataset.path);
        }
    });
    updateSelectedButton();
}

function updateSelectedButton() {
    const count = selectedFiles.size;
    elements.updateSelectedBtn.disabled = count === 0;
    elements.updateSelectedBtn.textContent = count > 0
        ? `Update Selected (${count})`
        : 'Update Selected';
}

async function checkForChanges() {
    if (!fileTreeData || fileTreeData.folders.length === 0) return;

    console.log('[NORA] Checking for changes...');

    let totalAdded = 0;
    let totalModified = 0;
    let totalDeleted = 0;
    let allChangedFiles = [];
    let folderPathForUpdate = '';

    for (const folder of fileTreeData.folders) {
        try {
            const response = await fetch(`${API_URL}/files/changes`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ folder_path: folder.path })
            });
            const changes = await response.json();

            if (changes.has_changes) {
                totalAdded += changes.added.length;
                totalModified += changes.modified.length;
                totalDeleted += changes.deleted.length;
                allChangedFiles = allChangedFiles.concat(changes.added, changes.modified);
                folderPathForUpdate = folder.path;
            }
        } catch (error) {
            console.error('[NORA] Change detection error:', error);
        }
    }

    detectedChanges = { files: allChangedFiles, folderPath: folderPathForUpdate };

    if (totalAdded > 0 || totalModified > 0 || totalDeleted > 0) {
        const parts = [];
        if (totalAdded > 0) parts.push(`${totalAdded} new`);
        if (totalModified > 0) parts.push(`${totalModified} modified`);
        if (totalDeleted > 0) parts.push(`${totalDeleted} deleted`);

        elements.changeMessage.textContent = `Changes detected: ${parts.join(', ')}`;
        elements.changeBanner.classList.remove('hidden');
        console.log('[NORA] Changes found:', parts.join(', '));
    } else {
        elements.changeBanner.classList.add('hidden');
    }
}

async function updateChangedFiles() {
    if (!detectedChanges || detectedChanges.files.length === 0) return;

    console.log('[NORA] Updating changed files...');

    try {
        const response = await fetch(`${API_URL}/files/update`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                folder_path: detectedChanges.folderPath,
                file_paths: detectedChanges.files
            })
        });

        const result = await response.json();
        console.log('[NORA] Update started:', result);

        elements.changeBanner.classList.add('hidden');
        alert(`Updating ${result.file_count} files. Check progress in Index tab.`);

    } catch (error) {
        console.error('[NORA] Update error:', error);
        alert('Failed to start update');
    }
}

async function updateSelectedFiles() {
    if (selectedFiles.size === 0) return;

    const filePaths = Array.from(selectedFiles);
    console.log('[NORA] Updating selected files:', filePaths.length);

    // Find folder path from first file
    let folderPath = '';
    if (fileTreeData && fileTreeData.folders.length > 0) {
        folderPath = fileTreeData.folders[0].path;
    }

    try {
        const response = await fetch(`${API_URL}/files/update`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                folder_path: folderPath,
                file_paths: filePaths
            })
        });

        const result = await response.json();
        console.log('[NORA] Update started:', result);

        selectedFiles.clear();
        elements.selectAllFiles.checked = false;
        updateSelectedButton();

        alert(`Updating ${result.file_count} files. Check progress in Index tab.`);

    } catch (error) {
        console.error('[NORA] Update error:', error);
        alert('Failed to start update');
    }
}

async function openFile(filePath, revealInFolder = false) {
    console.log('[NORA] Opening file:', filePath, 'reveal:', revealInFolder);

    try {
        const response = await fetch(`${API_URL}/files/open`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                file_path: filePath,
                reveal_in_folder: revealInFolder
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to open file');
        }

        console.log('[NORA] File opened successfully');
    } catch (error) {
        console.error('[NORA] Open file error:', error);
        alert(`Failed to open file: ${error.message}`);
    }
}
