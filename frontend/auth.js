const $ = (id) => document.getElementById(id);

const googleButton = $("google-auth-btn");
if (googleButton) {
  fetch("/api/auth/providers")
    .then((res) => (res.ok ? res.json() : null))
    .then((data) => {
      if (data && data.google) {
        googleButton.hidden = false;
      }
    })
    .catch(() => {});
}

const authErrorParam = new URLSearchParams(window.location.search).get("error");
if (authErrorParam) {
  const targetError = $("login-error") || $("signup-error");
  if (targetError) {
    if (authErrorParam === "google_not_configured") {
      targetError.textContent = "Google Sign-In is not configured yet. Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.";
    } else if (authErrorParam === "google_failed") {
      targetError.textContent = "Google Sign-In failed or was cancelled. Please try again.";
    }
  }
}

document.querySelectorAll("[data-password-toggle]").forEach((button) => {
  button.addEventListener("click", () => {
    const input = $(button.dataset.passwordToggle);
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    button.textContent = show ? "Hide" : "Show";
    button.setAttribute("aria-label", show ? "Hide password" : "Show password");
  });
});

async function submitAuth(form, endpoint, errorElement, submitButton) {
  errorElement.textContent = "";
  const values = Object.fromEntries(new FormData(form).entries());
  if (values.name !== undefined && values.name.trim().length < 2) {
    errorElement.textContent = "Enter your full name.";
    return;
  }
  if (!values.email || !values.email.includes("@")) {
    errorElement.textContent = "Enter a valid email address.";
    return;
  }
  if (values.password.length < 8) {
    errorElement.textContent = "Password must be at least 8 characters.";
    return;
  }
  if (values.confirm_password !== undefined && values.password !== values.confirm_password) {
    errorElement.textContent = "Passwords do not match.";
    return;
  }

  submitButton.disabled = true;
  submitButton.textContent = "Please wait...";
  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values),
    });
    let data = {};
    try {
      data = await response.json();
    } catch (_) {}
    if (!response.ok) {
      let message = "Authentication failed.";
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data.detail) && data.detail.length > 0) {
        message = data.detail
          .map((item) => (item.msg || "").replace(/^Value error,\s*/i, ""))
          .filter(Boolean)
          .join(" ") || message;
      }
      throw new Error(message);
    }
    window.location.assign("/app");
  } catch (error) {
    errorElement.textContent = error.message;
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = endpoint.includes("signup") ? "Create account" : "Log in";
  }
}

const loginForm = $("login-form");
if (loginForm) {
  loginForm.addEventListener("submit", (event) => {
    event.preventDefault();
    submitAuth(
      loginForm,
      "/api/auth/login",
      $("login-error"),
      $("login-submit"),
    );
  });
}

const signupForm = $("signup-form");
if (signupForm) {
  signupForm.addEventListener("submit", (event) => {
    event.preventDefault();
    submitAuth(
      signupForm,
      "/api/auth/signup",
      $("signup-error"),
      $("signup-submit"),
    );
  });
}
