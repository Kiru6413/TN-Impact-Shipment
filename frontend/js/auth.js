const BASE_URL = "http://127.0.0.1:5000";

// Fixed email mappings
const FIXED_ADMIN_EMAIL = "kiruthiga6413@gmail.com";
const FIXED_EXPERT_EMAIL = "radha6413@gmail.com";

function signup() {
    const data = {
        name: document.getElementById("name").value,
        email: document.getElementById("email").value,
        password: document.getElementById("password").value,
        role: document.getElementById("role").value
    };

    // Validate inputs
    if (!data.name || !data.email || !data.password) {
        alert("Please fill in all fields");
        return;
    }

    // Show loading state
    const signupBtn = document.querySelector('button[onclick="signup()"]');
    const originalText = signupBtn.innerText;
    signupBtn.innerText = '⏳ Creating account...';
    signupBtn.disabled = true;

    fetch(BASE_URL + "/api/signup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    })
    .then(res => {
        if (!res.ok) {
            throw new Error(`HTTP error! status: ${res.status}`);
        }
        return res.json();
    })
    .then(result => {
        alert(result.message);
        if (result.message === "Signup successful") {
            window.location.href = "login.html";
        }
    })
    .catch(err => {
        console.error("Signup error:", err);
        alert("Signup failed: " + err.message);
    })
    .finally(() => {
        // Reset button state
        signupBtn.innerText = originalText;
        signupBtn.disabled = false;
    });
}

function login() {
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    if (!email || !password) {
        alert("Please enter email and password");
        return;
    }

    // Show loading state
    const loginBtn = document.querySelector('button[onclick="login()"]');
    const originalText = loginBtn ? loginBtn.innerText : 'Login';
    if (loginBtn) {
        loginBtn.innerText = '⏳ Logging in...';
        loginBtn.disabled = true;
    }

    const data = {
        email: email,
        password: password
    };

    fetch(BASE_URL + "/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    })
    .then(res => {
        if (!res.ok) {
            throw new Error(`HTTP error! status: ${res.status}`);
        }
        return res.json();
    })
    .then(result => {
        if (result.message === "Login successful") {
            
            // Force correct roles for fixed accounts
            let finalRole = result.role;
            
            if (email === FIXED_ADMIN_EMAIL) {
                finalRole = "ADMIN";
                console.log("Forced ADMIN role for:", email);
            } else if (email === FIXED_EXPERT_EMAIL) {
                finalRole = "EXPERT";
                console.log("Forced EXPERT role for:", email);
            }
            
            // Store complete user data with forced role
            const userData = {
                name: result.name,
                email: result.email,
                role: finalRole,
                loginTime: new Date().toISOString()
            };
            
            localStorage.setItem("user", JSON.stringify(userData));
            
            // Clear any old format data
            localStorage.removeItem("name");
            localStorage.removeItem("role");
            
            console.log("User logged in:", userData);
            window.location.href = "/pages/dashboard.html";
        } else {
            alert("Login failed: Invalid credentials");
        }
    })
    .catch(err => {
        console.error("Login error:", err);
        alert("Login error: " + err.message);
    })
    .finally(() => {
        // Reset button state
        if (loginBtn) {
            loginBtn.innerText = originalText;
            loginBtn.disabled = false;
        }
    });
}

// Check if user is logged in and return user data
function getCurrentUser() {
    const userJson = localStorage.getItem("user");
    if (!userJson) {
        return null;
    }
    return JSON.parse(userJson);
}

// Check authentication and redirect if not logged in
function requireAuth() {
    const user = getCurrentUser();
    if (!user) {
        window.location.href = "/pages/login.html";
        return null;
    }
    return user;
}

// Logout function
function logout() {
    if (confirm("Are you sure you want to logout?")) {
        localStorage.removeItem("user");
        window.location.href = "login.html";
    }
}

// Debug function to check current user
function checkCurrentUser() {
    const user = getCurrentUser();
    if (user) {
        console.log("Current user:", user);
        alert(`Logged in as: ${user.name}\nRole: ${user.role}\nEmail: ${user.email}`);
    } else {
        alert("No user logged in");
    }
}

// Auto-redirect if already logged in (for login page)
function redirectIfLoggedIn() {
    const user = getCurrentUser();
    if (user) {
        console.log("User already logged in, redirecting to dashboard");
        window.location.href = "dashboard.html";
    }
}

// Initialize auth check on page load
document.addEventListener('DOMContentLoaded', function() {
    // Check if we're on login page
    if (window.location.pathname.includes('login.html')) {
        redirectIfLoggedIn();
    }
    
    // Check if we're on a protected page (dashboard, upload, etc.)
    const protectedPages = ['dashboard.html', 'upload.html', 'tracking.html'];
    const currentPage = window.location.pathname.split('/').pop();
    
    if (protectedPages.includes(currentPage)) {
        requireAuth();
    }
});