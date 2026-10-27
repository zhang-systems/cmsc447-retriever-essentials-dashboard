
async function loadPage(containerId, filePath) {
  const response = await fetch(filePath);

  if (!response.ok) {
    throw new Error(`Could not load ${filePath}`);
  }

  const html = await response.text();
  document.getElementById(containerId).innerHTML = html;
}

async function startDashboard() {
  try {
    await Promise.all([
      loadPage("loginContainer", "pages/login.html"),
      loadPage("uploadContainer", "pages/upload.html"),
      loadPage("usersContainer", "pages/user-roles.html")
    ]);

    // Start the existing dashboard code only after
    // all three HTML sections have loaded.
    
  const loginScript = document.createElement('script');
  loginScript.src = 'src/login.js';
  document.body.appendChild(loginScript);

  loginScript.onload = () => {
    const appScript = document.createElement('script');
    appScript.src = 'src/app.js?v=5.5';
    document.body.appendChild(appScript);
  };

  loginScript.onerror = () => {
    console.error('Could not load src/login.js');
    alert('Could not load the login script.');
  };

  } catch (error) {
    console.error("Dashboard startup failed:", error);
    document.body.innerHTML =
      "<p>Could not load the dashboard pages. " +
      "Please check the file paths and run the local server.</p>";
  }
}

startDashboard();
