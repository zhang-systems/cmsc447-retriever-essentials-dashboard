
/* =========================================
   LOGIN: Show or hide passwords
========================================= */

function bindPasswordToggles() {
  document.querySelectorAll('.toggle-password').forEach(button => {
    button.addEventListener('click', () => {
      const input = document.getElementById(button.dataset.password);
      if (!input) return;

      const showPassword = input.type === 'password';
      input.type = showPassword ? 'text' : 'password';

      button.textContent = showPassword ? '◉' : '⊘';
      button.setAttribute(
        'aria-label',
        showPassword ? 'Hide password' : 'Show password'
      );
      button.setAttribute('aria-pressed', String(showPassword));
    });
  });
}

/* =========================================
   LOGIN: Sign in
========================================= */

async function login() {
  const emailInput = document.getElementById('loginEmail');
  const passwordInput = document.getElementById('loginPassword');
  const message = document.getElementById('loginMessage');

  message.textContent = '';

  const email = emailInput.value.trim();
  const password = passwordInput.value;

  if (!/^[A-Za-z0-9._%+-]+@umbc\.edu$/i.test(email)) {
    message.textContent = 'Please enter a valid @umbc.edu email address.';
    emailInput.focus();
    return;
  }

  if (password.length < 8) {
    message.textContent = 'Your password must contain at least 8 characters.';
    passwordInput.focus();
    return;
  }

  try {
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      cache: 'no-store',
      body: JSON.stringify({ email, password })
    });

    const result = await response.json();

    if (response.ok) {
      applyRole(result.user);
      setAuthenticated(true);
      showPage('overview');
    } else {
      message.textContent =
        result.message || 'Sign in failed. Check your email and password.';
    }
  } catch (error) {
    console.error('Login error:', error);
    message.textContent = 'Could not connect to the server. Please try again.';
  }
}

/* =========================================
   LOGIN: Request access
========================================= */

async function requestAccess() {
  const name = document.getElementById('reqName').value.trim();
  const title = document.getElementById('reqTitle').value.trim();
  const email = document.getElementById('reqEmail').value.trim();
  const password = document.getElementById('reqPassword').value;
  const unit = document.getElementById('reqUnit').value;
  const message = document.getElementById('requestMessage');

  message.className = 'login-message';
  message.textContent = '';

  if (!name) {
    message.textContent = 'Please enter your full name.';
    document.getElementById('reqName').focus();
    return;
  }

  if (!/^[A-Za-z0-9._%+-]+@umbc\.edu$/i.test(email)) {
    message.textContent = 'Please use your @umbc.edu email address.';
    document.getElementById('reqEmail').focus();
    return;
  }

  if (password.length < 8) {
    message.textContent = 'Your password must contain at least 8 characters.';
    document.getElementById('reqPassword').focus();
    return;
  }

  try {
    const response = await fetch('/api/request-access', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ name, title, email, unit, password })
    });

    const result = await response.json();

    message.textContent =
      result.message || 'Could not send the access request.';

    if (response.ok && result.ok !== false) {
      message.classList.add('ok');
      document.getElementById('reqPassword').value = '';
    }
  } catch (error) {
    console.error('Request access error:', error);
    message.textContent = 'Could not connect to the server. Please try again.';
  }
}

/* =========================================
   LOGIN: Connect buttons
========================================= */

function bindLoginEvents() {
  const loginButton = document.getElementById('loginBtn');
  const passwordInput = document.getElementById('loginPassword');
  const requestButton = document.getElementById('showRequestBtn');
  const sendRequestButton = document.getElementById('sendRequestBtn');

  loginButton?.addEventListener('click', login);

  passwordInput?.addEventListener('keydown', event => {
    if (event.key === 'Enter') login();
  });

  requestButton?.addEventListener('click', () => {
    const form = document.getElementById('requestForm');
    form.hidden = !form.hidden;
  });

  sendRequestButton?.addEventListener('click', requestAccess);

  document.querySelectorAll('.demo-user').forEach(button => {
    button.addEventListener('click', () => {
      document.getElementById('loginEmail').value = button.dataset.email;
      document.getElementById('loginPassword').value = 'Retriever2026!';
      document.getElementById('loginPassword').focus();
    });
  });

  bindPasswordToggles();
}

/* Run after login.html has been inserted into the page. */
bindLoginEvents();
