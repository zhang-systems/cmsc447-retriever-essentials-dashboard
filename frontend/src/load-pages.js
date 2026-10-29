

async function loadHTML(containerId, filePath) {
    const container = document.getElementById(containerId);

    if (!container) {
        throw new Error(`Container not found: ${containerId}`);
    }

    const response = await fetch(filePath);

    if (!response.ok) {
        throw new Error(`Could not load ${filePath}`);
    }

    container.innerHTML = await response.text();
}

function loadScript(filePath) {
    return new Promise((resolve, reject) => {
        const script = document.createElement("script");

        script.src = filePath;
        script.onload = resolve;
        script.onerror = () => {
            reject(new Error(`Could not load ${filePath}`));
        };

        document.body.appendChild(script);
    });
}

async function startApplication() {
    try {
        // Load all HTML sections before JavaScript.
        await loadHTML("loginContainer", "src/login.html");
        await loadHTML("uploadContainer", "src/upload.html");
        await loadHTML("usersContainer", "src/user-roles.html");

        // Load login handlers first.
        await loadScript("src/login.js");

        // Load the existing dashboard application.
        await loadScript("src/app.js");
    } catch (error) {
        console.error("Application loading error:", error);
    }
}

startApplication();
