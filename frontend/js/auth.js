
const API_BASE_URL = "https://studyos-api-6jeo.onrender.com";

const messageElement = document.getElementById("message");

function showMessage(message, type = "error") {
    if (!messageElement) return;

    messageElement.textContent = message;
    messageElement.className = `message ${type}`;
}

async function sendRequest(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...options,
            credentials: "include",
            headers: {
                "Content-Type": "application/json",
                ...options.headers
            }
        });

        const data = await response.json();

        return {
            success: response.ok,
            status: response.status,
            data
        };

    } catch (error) {
        console.error("StudyOS authentication error:", error);

        return {
            success: false,
            status: 0,
            data: {
                message: "Unable to connect to the StudyOS server."
            }
        };
    }
}


// ==========================================
// GOOGLE LOGIN
// ==========================================

const googleLoginButton = document.getElementById(
    "googleLoginButton"
);

if (googleLoginButton) {
    googleLoginButton.addEventListener("click", () => {
        googleLoginButton.disabled = true;
        googleLoginButton.textContent = "Connecting to Google...";

        window.location.href = `${API_BASE_URL}/api/auth/google`;
    });
}


// ==========================================
// PASSWORD VISIBILITY
// ==========================================

document.querySelectorAll(".toggle-password").forEach(button => {
    button.addEventListener("click", () => {
        const input = document.getElementById(button.dataset.target);

        if (!input) return;

        const isHidden = input.type === "password";

        input.type = isHidden ? "text" : "password";
        button.textContent = isHidden ? "Hide" : "Show";
    });
});


// ==========================================
// PASSWORD LOGIN
// ==========================================

const loginForm = document.getElementById("loginForm");

if (loginForm) {
    loginForm.addEventListener("submit", async event => {
        event.preventDefault();

        const identifier = document.getElementById("identifier").value.trim();
        const password = document.getElementById("password").value;
        const submitButton = document.getElementById("submitButton");

        submitButton.disabled = true;
        submitButton.textContent = "Signing in...";

        const result = await sendRequest("/api/login", {
            method: "POST",
            body: JSON.stringify({
                identifier,
                password
            })
        });

        if (result.success) {
            window.location.href = "index.html";
            return;
        }

        showMessage(
            result.data.message || "Login failed. Please try again."
        );

        submitButton.disabled = false;
        submitButton.textContent = "Sign In";
    });
}


// ==========================================
// REGISTRATION
// ==========================================

const registerForm = document.getElementById("registerForm");

if (registerForm) {
    registerForm.addEventListener("submit", async event => {
        event.preventDefault();

        const username = document.getElementById("username").value.trim();
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        const submitButton = document.getElementById("submitButton");

        submitButton.disabled = true;
        submitButton.textContent = "Creating account...";

        const result = await sendRequest("/api/register", {
            method: "POST",
            body: JSON.stringify({
                username,
                email,
                password
            })
        });

        if (result.success) {
            showMessage(
                "Account created successfully! Redirecting to login...",
                "success"
            );

            setTimeout(() => {
                window.location.href = "login.html";
            }, 1200);

            return;
        }

        showMessage(
            result.data.message || "Registration failed. Please try again."
        );

        submitButton.disabled = false;
        submitButton.textContent = "Create Account";
    });
}


// ==========================================
// REQUEST PASSWORD RESET
// ==========================================

const forgotPasswordForm = document.getElementById(
    "forgotPasswordForm"
);

if (forgotPasswordForm) {
    forgotPasswordForm.addEventListener("submit", async event => {
        event.preventDefault();

        const email = document.getElementById("resetEmail").value.trim();
        const submitButton = document.getElementById("forgotPasswordButton");

        submitButton.disabled = true;
        submitButton.textContent = "Sending...";

        const result = await sendRequest(
            "/api/password-reset/request",
            {
                method: "POST",
                body: JSON.stringify({ email })
            }
        );

        if (result.success) {
            showMessage(
                result.data.message ||
                "If an account exists for that email, a reset link will be sent.",
                "success"
            );
        } else {
            showMessage(
                result.data.message ||
                "Unable to process your request. Please try again."
            );
        }

        submitButton.disabled = false;
        submitButton.textContent = "Send Reset Link";
    });
}


// ==========================================
// CONFIRM PASSWORD RESET
// ==========================================

const resetPasswordForm = document.getElementById(
    "resetPasswordForm"
);

if (resetPasswordForm) {
    resetPasswordForm.addEventListener("submit", async event => {
        event.preventDefault();

        const newPassword = document.getElementById("newPassword").value;
        const confirmPassword = document.getElementById("confirmPassword").value;

        const submitButton = document.getElementById(
            "resetPasswordButton"
        );

        const urlParams = new URLSearchParams(window.location.search);
        const token = urlParams.get("token");

        if (!token) {
            showMessage(
                "This password reset link is invalid or missing."
            );
            return;
        }

        if (newPassword !== confirmPassword) {
            showMessage("The passwords do not match.");
            return;
        }

        if (newPassword.length < 8) {
            showMessage("Your password must contain at least 8 characters.");
            return;
        }

        submitButton.disabled = true;
        submitButton.textContent = "Resetting password...";

        const result = await sendRequest(
            "/api/password-reset/confirm",
            {
                method: "POST",
                body: JSON.stringify({
                    token,
                    password: newPassword
                })
            }
        );

        if (result.success) {
            showMessage(
                "Password reset successfully! Redirecting to login...",
                "success"
            );

            resetPasswordForm.reset();

            setTimeout(() => {
                window.location.href = "login.html";
            }, 1800);

            return;
        }

        showMessage(
            result.data.message ||
            "Unable to reset your password. The link may have expired."
        );

        submitButton.disabled = false;
        submitButton.textContent = "Reset Password";
    });
}


// ==========================================
// EXISTING SESSION CHECK
// ==========================================

async function checkExistingSession() {
    const isAuthPage = loginForm || registerForm;

    if (!isAuthPage) return;

    const result = await sendRequest("/api/me");

    if (result.success) {
        window.location.href = "index.html";
    }
}

checkExistingSession();
