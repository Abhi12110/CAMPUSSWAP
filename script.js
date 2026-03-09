/**
 * CampusSwap - Functional Logic & Mock Database
 */

// --- Mock Database ---

const db = {
    currentUser: {
        id: 'u1',
        name: 'John Doe',
        major: 'Computer Science',
        year: 'Senior',
        avatar: 'JD',
        isAdmin: false
    },
    
    categories: [
        { id: 'c1', name: 'Tech & Electronics', icon: '💻' },
        { id: 'c2', name: 'Textbooks', icon: '📚' },
        { id: 'c3', name: 'Dorm & Furniture', icon: '🛋️' },
        { id: 'c4', name: 'Tickets & Events', icon: '🎫' },
        { id: 'c5', name: 'Clothing', icon: '👕' }
    ],

    listings: [
        {
            id: 'l1',
            sellerId: 'u2',
            title: 'MacBook Pro M1 (2020)',
            categoryId: 'c1',
            categoryName: 'Electronics',
            price: 750,
            condition: 'Excellent',
            image: 'assets/used_macbook.png',
            dateListed: '2026-03-05'
        },
        {
            id: 'l2',
            sellerId: 'u3',
            title: 'Calculus: Early Transcendentals',
            categoryId: 'c2',
            categoryName: 'Textbooks',
            price: 45,
            condition: 'Good',
            image: 'assets/used_textbook.png',
            dateListed: '2026-03-07'
        },
        {
            id: 'l3',
            sellerId: 'u1', // Owned by current user
            title: 'University Physics 15th Ed',
            categoryId: 'c2',
            categoryName: 'Textbooks',
            price: 30,
            condition: 'Fair',
            image: 'assets/used_textbook.png',
            dateListed: '2026-03-08'
        },
        {
            id: 'l4',
            sellerId: 'u4',
            title: 'iPad Pro 11" 256GB',
            categoryId: 'c1',
            categoryName: 'Electronics',
            price: 500,
            condition: 'Like New',
            image: 'assets/used_macbook.png', // reusing mock image
            dateListed: '2026-03-09'
        }
    ]
};

// --- Core Rendering Functions ---

/**
 * Generates HTML for a single item card
 * @param {Object} item - Listing object
 * @param {boolean} isOwnerView - True if rendering on the user's profile to show Edit buttons
 */
function createItemCardHTML(item, isOwnerView = false) {
    const actionHTML = isOwnerView 
        ? `<div class="listing-actions"><button class="action-btn edit-btn" onclick="editItem('${item.id}')">Edit</button></div>`
        : '';
        
    const btnHTML = isOwnerView
        ? `<span class="item-condition-minimal">${item.condition}</span>`
        : `<button class="buy-btn" onclick="contactSeller('${item.id}')">Message</button>`;

    // On the market page we styled condition differently initially, 
    // but we moved to `item-condition-minimal` in the redesign so we'll standardize that.
    return `
        <div class="item-card minimal-card ${isOwnerView ? 'my-listing-card' : ''}" data-id="${item.id}">
            <div class="item-image-wrapper">
                <img src="${item.image}" alt="${item.title}" class="item-image">
                ${actionHTML}
            </div>
            <div class="item-info">
                <h3 class="item-name">${item.title}</h3>
                <p class="item-major">${item.categoryName}</p>
                <div class="item-price-wrapper">
                    <span class="item-price">$${item.price}</span>
                    ${btnHTML}
                    ${!isOwnerView ? `<span class="item-condition-minimal" style="display:none;">${item.condition}</span>` : ''}
                </div>
            </div>
        </div>
    `;
}

// --- Authentication & Routing Logic ---

// Simple mock hash function to obscure passwords in localStorage
// Note: In a real app, this MUST be done securely on a backend server.
function mockHash(str) {
    return btoa(str); // Base64 encoding for basic obfuscation
}

// Function to check if user is logged in
function checkAuth() {
    return localStorage.getItem('isLoggedIn') === 'true';
}

function requireAuth() {
    if (!checkAuth()) {
        window.location.href = 'login.html';
    }
}

// Function to handle Navbar UI based on Auth State
function updateNavbarAuth() {
    const userIcons = document.querySelectorAll('.user-icon');
    const navRightList = document.querySelectorAll('.nav-right');
    const currentUserStr = localStorage.getItem('currentUser');
    let currentUser = null;
    
    if (currentUserStr) {
        currentUser = JSON.parse(currentUserStr);
    }
    
    if (checkAuth() && currentUser) {
        // Add Admin Link if user is an admin
        if (currentUser.isAdmin) {
            navRightList.forEach(nav => {
                // Check if admin link already exists to avoid duplicates
                if (!nav.querySelector('.admin-nav-icon')) {
                    const adminHtml = `
                        <a href="admin.html" class="admin-nav-icon" title="Admin Dashboard">
                            <!-- Gear Icon -->
                            <svg viewBox="0 0 24 24" width="24" height="24" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round">
                                <circle cx="12" cy="12" r="3"></circle>
                                <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
                            </svg>
                        </a>
                    `;
                    // Insert before the user profile icon
                    const userIcon = nav.querySelector('.user-icon');
                    if(userIcon) {
                        userIcon.insertAdjacentHTML('beforebegin', adminHtml);
                    }
                }
            });
        }

        userIcons.forEach(icon => {
            icon.addEventListener('click', (e) => {
                e.preventDefault();
                // Simple toggle: If on profile, add logout option. For now just clicking it prompts logout
                if (window.location.pathname.includes('profile.html')) {
                    if (confirm("Would you like to log out?")) {
                        localStorage.removeItem('isLoggedIn');
                        window.location.href = 'index.html';
                    }
                } else {
                    window.location.href = 'profile.html';
                }
            });
        });
    } else {
        userIcons.forEach(icon => {
            // Redirect non-logged in users to login
            icon.href = 'login.html';
        });
    }
}

// --- Page Specific Logic ---

document.addEventListener('DOMContentLoaded', () => {
    
    const currentPath = window.location.pathname;

    // Apply auth state to Navbar
    updateNavbarAuth();

    /* == LOGIN PAGE LOGIC == */
    const authForm = document.getElementById('auth-form');
    if (authForm) {
        // If already logged in, redirect away from login page
        if (checkAuth()) {
            window.location.href = 'profile.html';
        }

        // Initialize user database in localStorage if it doesn't exist
        if (!localStorage.getItem('registeredUsers')) {
            // Include a mock admin user for tracking purposes with obfuscated password
            const initialUsers = [{
                email: 'admin@heritageit.edu.in',
                password: mockHash('password123'),
                name: 'System Admin',
                department: 'Administration',
                roll: 'ADMIN01',
                isAdmin: true
            }];
            localStorage.setItem('registeredUsers', JSON.stringify(initialUsers));
        }

        // Expose toggle globally for the inline onclick handler
        window.toggleAuthMode = function(mode) {
            const registerFields = document.getElementById('register-fields');
            const submitBtn = document.getElementById('auth-submit-btn');
            const subtitleText = document.getElementById('auth-subtitle-text');
            const btnLogin = document.getElementById('btn-show-login');
            const btnRegister = document.getElementById('btn-show-register');
            
            // Toggle form state attribute
            authForm.setAttribute('data-mode', mode);

            if (mode === 'register') {
                registerFields.style.display = 'block';
                submitBtn.textContent = 'Create Account';
                subtitleText.textContent = 'Join your campus marketplace.';
                btnLogin.classList.remove('active');
                btnRegister.classList.add('active');
                
                // Add required attribute to fields
                document.getElementById('auth-name').required = true;
                document.getElementById('auth-dept').required = true;
                document.getElementById('auth-roll').required = true;
            } else {
                registerFields.style.display = 'none';
                submitBtn.textContent = 'Log In';
                subtitleText.textContent = 'Verify your student email to access the marketplace.';
                btnRegister.classList.remove('active');
                btnLogin.classList.add('active');
                
                // Remove required attribute
                document.getElementById('auth-name').required = false;
                document.getElementById('auth-dept').required = false;
                document.getElementById('auth-roll').required = false;
            }
        };

        // Initialize as login by default
        authForm.setAttribute('data-mode', 'login');

        authForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const emailInput = document.getElementById('auth-email').value;
            const passwordInput = document.getElementById('auth-password').value;
            const errorDiv = document.getElementById('email-error');
            const mode = authForm.getAttribute('data-mode');
            
            // Validate student email domain
            if (!emailInput.endsWith('@heritageit.edu.in')) {
                errorDiv.textContent = 'Invalid domain. Must use a @heritageit.edu.in email.';
                return;
            }
            
            // Get registered users
            let users = JSON.parse(localStorage.getItem('registeredUsers')) || [];

            if (mode === 'register') {
                // Check if user already exists
                if (users.find(u => u.email === emailInput)) {
                    errorDiv.textContent = 'An account with this email already exists. Please log in.';
                    return;
                }

                const nameInput = document.getElementById('auth-name').value;
                const deptInput = document.getElementById('auth-dept').value;
                const rollInput = document.getElementById('auth-roll').value;

                // Create new user object with mock hashed password
                const newUser = {
                    email: emailInput,
                    password: mockHash(passwordInput), 
                    name: nameInput,
                    department: deptInput,
                    roll: rollInput,
                    isAdmin: false
                };
                
                users.push(newUser);
                localStorage.setItem('registeredUsers', JSON.stringify(users));
                
                // Log them in immediately
                localStorage.setItem('isLoggedIn', 'true');
                localStorage.setItem('currentUser', JSON.stringify(newUser));
                window.location.href = 'profile.html';

            } else {
                // Login Flow
                // Verify with hashed password
                const hashedInput = mockHash(passwordInput);
                const user = users.find(u => u.email === emailInput && u.password === hashedInput);
                if (user) {
                    errorDiv.textContent = '';
                    localStorage.setItem('isLoggedIn', 'true');
                    localStorage.setItem('currentUser', JSON.stringify(user));
                    
                    // Route to admin if they are an admin
                    if (user.isAdmin) {
                        window.location.href = 'admin.html';
                    } else {
                        window.location.href = 'profile.html';
                    }
                } else {
                    errorDiv.textContent = 'Invalid email or password.';
                }
            }
        });
    }

    /* == HOME PAGE & MARKET PAGE LOGIC == */
    const marketGrid = document.querySelector('.market .item-grid');
    if (marketGrid && !marketGrid.closest('.profile-listings')) {
        renderMarketItems(db.listings);

        // Search functionality (Market Page)
        const searchInput = document.querySelector('.minimal-search-input');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                const term = e.target.value.toLowerCase();
                const filtered = db.listings.filter(item => 
                    item.title.toLowerCase().includes(term) || 
                    item.categoryName.toLowerCase().includes(term)
                );
                renderMarketItems(filtered);
            });
        }
        
        // Sell Button Logic
        const sellBtns = document.querySelectorAll('.minimal-sell-btn, .home-secondary-btn');
        sellBtns.forEach(btn => {
            if(btn.textContent.includes('List an Item')) {
                btn.addEventListener('click', (e) => {
                    e.preventDefault();
                    alert("Mock 'Create Listing' Modal Opened!");
                });
            }
        });
    }

    /* == PROFILE PAGE LOGIC == */
    const profileGrid = document.querySelector('.profile-listings .item-grid');
    if (profileGrid) {
        // Protect Profile Route
        requireAuth();

        renderProfileItems();
        
        // Tab switching logic
        const tabs = document.querySelectorAll('.profile-tab');
        tabs.forEach(tab => {
            tab.addEventListener('click', (e) => {
                // Remove active class from all
                tabs.forEach(t => t.classList.remove('active-tab'));
                // Add to clicked
                e.target.classList.add('active-tab');
                
                // Very basic mock tab switching
                if (e.target.textContent === 'My Listings') {
                    renderProfileItems();
                } else {
                    profileGrid.innerHTML = `<p style="grid-column: 1/-1; text-align:center; color:#86868b; padding: 40px;">No items in ${e.target.textContent} yet.</p>`;
                }
            });
        });
        
        // Edit Profile Button
        const editProfileBtn = document.querySelector('.profile-edit-btn');
        if(editProfileBtn){
            editProfileBtn.addEventListener('click', () => {
                alert("Edit Profile settings opened!");
            });
        }
    }

    /* == ADMIN PAGE LOGIC == */
    const adminTableBody = document.getElementById('admin-user-table-body');
    if (adminTableBody) {
        // Fetch all users
        let users = JSON.parse(localStorage.getItem('registeredUsers')) || [];
        
        // Populate the table
        let html = '';
        users.forEach(u => {
            html += `
                <tr>
                    <td style="font-weight: 500;">${u.name || '-'}</td>
                    <td style="color: #6e6e73;">${u.email}</td>
                    <td>${u.department || '-'}</td>
                    <td style="font-family: monospace; color: #86868b;">${u.roll || '-'}</td>
                    <td>${u.isAdmin ? '<span class="admin-badge">Admin</span>' : 'Student'}</td>
                </tr>
            `;
        });
        adminTableBody.innerHTML = html;
    }
});

function renderMarketItems(items) {
    const marketGrid = document.querySelector('.market .item-grid');
    if(!marketGrid) return;
    
    marketGrid.innerHTML = '';
    
    if (items.length === 0) {
        marketGrid.innerHTML = `<p style="grid-column: 1/-1; text-align:center; color:#86868b;">No items found matching your search.</p>`;
        return;
    }
    
    items.forEach(item => {
        // Exclude current user's items from the general market by default
        if (item.sellerId !== db.currentUser.id) {
            marketGrid.innerHTML += createItemCardHTML(item, false);
        }
    });
}

function renderProfileItems() {
    const profileGrid = document.querySelector('.profile-listings .item-grid');
    if(!profileGrid) return;
    
    const userItems = db.listings.filter(item => item.sellerId === db.currentUser.id);
    
    let html = '';
    userItems.forEach(item => {
        html += createItemCardHTML(item, true);
    });
    
    // Always append the 'Create New' card at the end of profile listings
    html += `
        <a href="#" class="item-card minimal-card new-listing-card" onclick="alert('Create Listing Modal Placeholder'); return false;">
            <div class="new-listing-content">
                <div class="new-listing-icon">+</div>
                <span>Create New Listing</span>
            </div>
        </a>
    `;
    
    profileGrid.innerHTML = html;
}

// --- Interactive Action Handlers ---

function contactSeller(itemId) {
    const item = db.listings.find(l => l.id === itemId);
    if(item) {
        alert(`Opening message thread for: ${item.title} ($${item.price})`);
    }
}

function editItem(itemId) {
    const item = db.listings.find(l => l.id === itemId);
    if(item) {
        alert(`Opening edit modal for your listing: ${item.title}`);
    }
}
