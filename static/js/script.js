/* ============================================
   Offline Learning Platform - JavaScript
   Connected to Flask backend API
   ============================================ */

// ============================================
// API CONFIGURATION
// ============================================

const API_BASE = ''; // Same origin as Flask app

// ============================================
// GLOBAL STATE
// ============================================

let currentUserRole = null; // 'teacher' or 'student'

// ============================================
// DOM ELEMENTS
// ============================================

const loginSection = document.getElementById('loginSection');
const mainDashboard = document.getElementById('mainDashboard');
const loginForm = document.getElementById('loginForm');
const loginError = document.getElementById('loginError');
const usernameInput = document.getElementById('username');
const passwordInput = document.getElementById('password');
const searchInput = document.getElementById('searchInput');
const lessonsContainer = document.getElementById('lessonsContainer');
const noResults = document.getElementById('noResults');
const loadingMessage = document.getElementById('loadingMessage');
const logoutBtn = document.getElementById('logoutBtn');
const uploadBtn = document.getElementById('uploadBtn');
const uploadSection = document.getElementById('uploadSection');
const uploadForm = document.getElementById('uploadForm');
const uploadError = document.getElementById('uploadError');
const uploadSuccess = document.getElementById('uploadSuccess');
const cancelUploadBtn = document.getElementById('cancelUploadBtn');
const lectureFileInput = document.getElementById('lectureFile');
const lectureTitleInput = document.getElementById('lectureTitle');

// ============================================
// UTILITY FUNCTIONS
// ============================================

/**
 * Show an element by removing 'hidden' class
 */
function showElement(element) {
    element.classList.remove('hidden');
}

/**
 * Hide an element by adding 'hidden' class
 */
function hideElement(element) {
    element.classList.add('hidden');
}

/**
 * Display error message
 */
function showError(element, message) {
    element.textContent = message;
    element.classList.add('show');
    
    // Hide error after 5 seconds
    setTimeout(() => {
        element.classList.remove('show');
    }, 5000);
}

/**
 * Clear error message
 */
function clearError(element) {
    element.classList.remove('show');
    element.textContent = '';
}

/**
 * Display success message
 */
function showSuccess(message) {
    uploadSuccess.textContent = message;
    uploadSuccess.classList.add('show');
    
    // Hide success after 5 seconds
    setTimeout(() => {
        uploadSuccess.classList.remove('show');
    }, 5000);
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Format date string for display
 */
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { 
        year: 'numeric', 
        month: 'short', 
        day: 'numeric' 
    });
}

// ============================================
// API FUNCTIONS
// ============================================

/**
 * Check if user is logged in (via session) and get role
 */
async function checkSession() {
    try {
        const response = await fetch(`${API_BASE}/check_session`);
        const data = await response.json();
        if (data.logged_in === true) {
            currentUserRole = data.role || null;
            return { loggedIn: true, role: data.role };
        }
        return { loggedIn: false, role: null };
    } catch (error) {
        console.error('Error checking session:', error);
        return { loggedIn: false, role: null };
    }
}

/**
 * Login via API
 */
async function apiLogin(username, password) {
    try {
        const response = await fetch(`${API_BASE}/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            currentUserRole = data.role || null;
            return { success: true, role: data.role };
        } else {
            return { success: false, message: data.message || 'Login failed' };
        }
    } catch (error) {
        console.error('Login error:', error);
        return { success: false, message: 'Network error. Please try again.' };
    }
}

/**
 * Logout via API
 */
async function apiLogout() {
    try {
        const response = await fetch(`${API_BASE}/logout`);
        const data = await response.json();
        return data.success === true;
    } catch (error) {
        console.error('Logout error:', error);
        return false;
    }
}

/**
 * Fetch lectures from API
 */
async function fetchLectures() {
    try {
        showElement(loadingMessage);
        hideElement(noResults);
        
        const response = await fetch(`${API_BASE}/lectures`);
        
        if (response.status === 401) {
            // Unauthorized - redirect to login
            showLogin();
            return [];
        }
        
        const data = await response.json();
        hideElement(loadingMessage);
        
        if (data.lectures) {
            return data.lectures;
        }
        return [];
    } catch (error) {
        console.error('Error fetching lectures:', error);
        hideElement(loadingMessage);
        showError(loginError, 'Error loading lectures. Please refresh the page.');
        return [];
    }
}

/**
 * Upload file via API
 */
async function uploadFile(file, title) {
    try {
        const formData = new FormData();
        formData.append('file', file);
        if (title) {
            formData.append('title', title);
        }
        
        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            return { success: true, message: data.message };
        } else {
            return { success: false, message: data.message || 'Upload failed' };
        }
    } catch (error) {
        console.error('Upload error:', error);
        return { success: false, message: 'Network error. Please try again.' };
    }
}

// ============================================
// LOGIN FUNCTIONALITY
// ============================================

/**
 * Handle login form submission
 */
async function handleLogin(event) {
    event.preventDefault();
    clearError(loginError);
    
    const username = usernameInput.value.trim();
    const password = passwordInput.value;
    
    if (!username || !password) {
        showError(loginError, 'Please enter both username and password.');
        return;
    }
    
    const result = await apiLogin(username, password);
    
    if (result.success) {
        // Successful login
        showDashboard();
        loginForm.reset();
    } else {
        // Failed login
        showError(loginError, result.message || 'Invalid username or password. Please try again.');
        passwordInput.value = '';
        passwordInput.focus();
    }
}

/**
 * Handle logout
 */
async function handleLogout() {
    await apiLogout();
    currentUserRole = null; // Clear role
    showLogin();
}

/**
 * Show login page
 */
function showLogin() {
    hideElement(mainDashboard);
    showElement(loginSection);
    usernameInput.focus();
}

/**
 * Show main dashboard
 */
async function showDashboard() {
    hideElement(loginSection);
    showElement(mainDashboard);
    
    // Update UI based on user role
    updateUIForRole();
    
    // Load lectures from API
    await loadLectures();
    
    // Focus on search input for accessibility
    searchInput.focus();
}

/**
 * Update UI elements based on user role
 */
function updateUIForRole() {
    const roleDisplay = document.getElementById('roleDisplay');
    const heroTitle = document.querySelector('.hero h2');
    const heroDescription = document.querySelector('.hero p');
    
    if (currentUserRole === 'student') {
        // Hide upload button for students
        if (uploadBtn) hideElement(uploadBtn);
        
        // Update role display
        if (roleDisplay) {
            roleDisplay.textContent = 'Student';
            roleDisplay.className = 'role-badge role-student';
        }
        
        // Update hero section for students
        if (heroTitle) {
            heroTitle.textContent = 'Welcome, Student! 🌟 Start Learning!';
        }
        if (heroDescription) {
            heroDescription.textContent = 'Browse and explore educational content. Click Preview to view lessons or Download to save them for offline learning!';
        }
    } else if (currentUserRole === 'teacher') {
        // Show upload button for teachers
        if (uploadBtn) showElement(uploadBtn);
        
        // Update role display
        if (roleDisplay) {
            roleDisplay.textContent = 'Teacher';
            roleDisplay.className = 'role-badge role-teacher';
        }
        
        // Update hero section for teachers
        if (heroTitle) {
            heroTitle.textContent = 'Welcome to Your Learning Adventure! 🌟';
        }
        if (heroDescription) {
            heroDescription.textContent = 'Discover amazing lessons and educational content designed just for you. Explore, learn, and grow!';
        }
    }
}

// ============================================
// LECTURE MANAGEMENT
// ============================================

/**
 * Load lectures from API and render (stores for filtering)
 */
async function loadLectures() {
    const lectures = await fetchLectures();
    allLectures = lectures; // Store for filtering
    renderLessons(lectures);
}

/**
 * Render lesson cards
 */
function renderLessons(lessons) {
    lessonsContainer.innerHTML = '';
    
    if (lessons.length === 0) {
        showElement(noResults);
        return;
    }
    
    hideElement(noResults);
    
    lessons.forEach((lesson, index) => {
        const card = createLessonCard(lesson, index);
        lessonsContainer.appendChild(card);
    });
}

/**
 * Create a lesson card element
 */
function createLessonCard(lesson, index) {
    const card = document.createElement('div');
    card.className = 'lesson-card';
    card.style.animationDelay = `${index * 0.1}s`;
    
    const uploadDate = lesson.upload_date ? formatDate(lesson.upload_date) : '';
    
    card.innerHTML = `
        <div class="lesson-thumbnail" role="img" aria-label="${escapeHtml(lesson.title)} thumbnail">
            ${lesson.icon || '📎'}
        </div>
        <h3 class="lesson-title">${escapeHtml(lesson.title)}</h3>
        ${uploadDate ? `<p class="lesson-date">Uploaded: ${uploadDate}</p>` : ''}
        <div class="lesson-actions">
            <button class="btn btn-secondary" onclick="handlePreview(${lesson.id})" aria-label="Preview ${escapeHtml(lesson.title)}">
                Preview
            </button>
            <button class="btn btn-outline" onclick="handleDownload(${lesson.id})" aria-label="Download ${escapeHtml(lesson.title)}">
                Download
            </button>
        </div>
    `;
    
    return card;
}

/**
 * Handle preview button click
 */
function handlePreview(lectureId) {
    window.open(`${API_BASE}/preview/${lectureId}`, '_blank');
}

/**
 * Handle download button click
 */
function handleDownload(lectureId) {
    window.location.href = `${API_BASE}/download/${lectureId}`;
}

// ============================================
// UPLOAD FUNCTIONALITY
// ============================================

/**
 * Show upload section
 */
function showUploadSection() {
    showElement(uploadSection);
    uploadSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    lectureTitleInput.focus();
}

/**
 * Hide upload section
 */
function hideUploadSection() {
    hideElement(uploadSection);
    uploadForm.reset();
    clearError(uploadError);
    clearError(uploadSuccess);
}

/**
 * Handle upload form submission
 */
async function handleUpload(event) {
    event.preventDefault();
    clearError(uploadError);
    clearError(uploadSuccess);
    
    const file = lectureFileInput.files[0];
    const title = lectureTitleInput.value.trim();
    
    if (!file) {
        showError(uploadError, 'Please select a file to upload.');
        return;
    }
    
    // Check file size (50MB max for Raspberry Pi)
    const maxSize = 50 * 1024 * 1024;
    if (file.size > maxSize) {
        showError(uploadError, `File is too large. Maximum size is 50MB. Your file: ${(file.size / (1024*1024)).toFixed(1)}MB`);
        return;
    }
    
    // Disable form during upload
    const submitBtn = uploadForm.querySelector('button[type="submit"]');
    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = 'Uploading...';
    
    try {
        const result = await uploadFile(file, title);
        
        if (result.success) {
            showSuccess('File uploaded successfully!');
            uploadForm.reset();
            
            // Reload lectures
            await loadLectures();
            
            // Hide upload section after a delay
            setTimeout(() => {
                hideUploadSection();
            }, 2000);
        } else {
            showError(uploadError, result.message || 'Upload failed. Please try again.');
        }
    } catch (error) {
        console.error('Upload error:', error);
        showError(uploadError, 'An error occurred during upload. Please try again.');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = originalText;
    }
}

// ============================================
// SEARCH FUNCTIONALITY
// ============================================

// Store all lectures for filtering
let allLectures = [];

/**
 * Filter lessons based on search query
 */
function filterLessons(query) {
    const searchTerm = query.toLowerCase().trim();
    
    if (searchTerm === '') {
        renderLessons(allLectures);
        return;
    }
    
    const filtered = allLectures.filter(lesson => 
        lesson.title.toLowerCase().includes(searchTerm) ||
        (lesson.filename && lesson.filename.toLowerCase().includes(searchTerm))
    );
    
    renderLessons(filtered);
}

/**
 * Handle search input
 */
function handleSearch(event) {
    const query = event.target.value;
    filterLessons(query);
}


// ============================================
// INITIALIZATION
// ============================================

/**
 * Initialize the application
 */
async function init() {
    // Check if user is already logged in
    const sessionData = await checkSession();
    
    if (sessionData.loggedIn) {
        currentUserRole = sessionData.role;
        showDashboard();
    } else {
        showLogin();
    }
    
    // Attach event listeners
    loginForm.addEventListener('submit', handleLogin);
    searchInput.addEventListener('input', handleSearch);
    logoutBtn.addEventListener('click', handleLogout);
    uploadBtn.addEventListener('click', showUploadSection);
    uploadForm.addEventListener('submit', handleUpload);
    cancelUploadBtn.addEventListener('click', hideUploadSection);
    
    // Keyboard accessibility for login
    usernameInput.addEventListener('keypress', (event) => {
        if (event.key === 'Enter') {
            loginForm.dispatchEvent(new Event('submit'));
        }
    });
    
    passwordInput.addEventListener('keypress', (event) => {
        if (event.key === 'Enter') {
            loginForm.dispatchEvent(new Event('submit'));
        }
    });
}

// ============================================
// START APPLICATION
// ============================================

// Run initialization when DOM is loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}

