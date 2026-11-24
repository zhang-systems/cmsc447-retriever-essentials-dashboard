
function bindPasswordToggles() {
    document.querySelectorAll(".toggle-password").forEach(button => {
        button.addEventListener("click", () => {
            const inputId = button.dataset.password;
            const passwordInput = document.getElementById(inputId);

            if (!passwordInput) {
                return;
            }

            const showPassword = passwordInput.type === "password";

            passwordInput.type = showPassword ? "text" : "password";
            button.textContent = showPassword ? "Hide" : "Show";
            button.setAttribute(
                "aria-label",
                showPassword ? "Hide password" : "Show password"
            );
        });
    });
}

function validUMBCEmail(email) {
    return /^[A-Za-z0-9._%+-]+@umbc\.edu$/i.test(email.trim());
}

const MAX_PASSWORD_LENGTH = 30;

async function login() {
    const emailInput = document.getElementById("loginEmail");
    const passwordInput = document.getElementById("loginPassword");

    const email = emailInput.value.trim();
    const password = passwordInput.value;

    if (!validUMBCEmail(email)) {
        alert("Please enter a valid UMBC email address.");
        emailInput.focus();
        return;
    }

    if (!password) {
        alert("Please enter your password.");
        passwordInput.focus();
        return;
    }

    if (password.length > MAX_PASSWORD_LENGTH) {
        alert(`Password must be ${MAX_PASSWORD_LENGTH} characters or fewer.`);
        passwordInput.focus();
        return;
    }

    try {
        const response = await fetch("/api/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email, password })
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.message || result.error || "Login failed.");
            return;
        }

        if (typeof applyRole === "function") {
            applyRole(result.user);
        }

        if (typeof setAuthenticated === "function") {
            setAuthenticated(true);
        }

        if (typeof showPage === "function") {
            showPage("overview");
        }
    } catch (error) {
        console.error("Login error:", error);
        alert("Could not connect to the server. Please try again.");
    }
}

async function requestAccess() {
    const name = document.getElementById("reqName").value.trim();
    const title = document.getElementById("reqTitle").value.trim();
    const emailInput = document.getElementById("reqEmail");
    const email = emailInput.value.trim();
    const unit = document.getElementById("reqUnit").value;
    const password = document.getElementById("reqPassword").value;

    if (!name || !unit || !password) {
        alert("Please complete all required fields.");
        return;
    }

    if (!validUMBCEmail(email)) {
        alert("Please enter a valid UMBC email address.");
        emailInput.focus();
        return;
    }

    if (password.length < 8 || password.length > MAX_PASSWORD_LENGTH) {
        alert(`Password must be 8 to ${MAX_PASSWORD_LENGTH} characters.`);
        document.getElementById("reqPassword").focus();
        return;
    }

    try {
        const response = await fetch("/api/request-access", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                name,
                title,
                email,
                unit,
                password
            })
        });

        const result = await response.json();

        if (!response.ok) {
            alert(
                result.message ||
                result.error ||
                "Could not submit your access request."
            );
            return;
        }

        alert(result.message || "Your access request was submitted.");

        // requestForm is a <div>, not a <form>; clear its inputs explicitly.
        document.getElementById("reqName").value = "";
        document.getElementById("reqTitle").value = "";
        document.getElementById("reqEmail").value = "";
        document.getElementById("reqPassword").value = "";
    } catch (error) {
        console.error("Access request error:", error);
        alert("Could not connect to the server. Please try again.");
    }
}

function bindLoginEvents() {
    const loginButton = document.getElementById("loginBtn");
    const passwordInput = document.getElementById("loginPassword");
    const requestButton = document.getElementById("sendRequestBtn");
    const requestForm = document.getElementById("requestForm");

    if (loginButton) {
        loginButton.addEventListener("click", login);
    }

    if (passwordInput) {
        passwordInput.addEventListener("keydown", event => {
            if (event.key === "Enter") {
                login();
            }
        });
    }

    if (requestButton) {
        requestButton.addEventListener("click", requestAccess);
    }

    if (requestForm) {
        requestForm.addEventListener("submit", event => {
            event.preventDefault();
            requestAccess();
        });
    }

    const requestToggle = document.getElementById("showRequestBtn");

    if (requestToggle) {
        requestToggle.addEventListener("click", () => {
            const form = document.getElementById("requestForm");

            if (form) {
                form.hidden = !form.hidden;
            }
        });
    }

    bindPasswordToggles();
}

bindLoginEvents();
