const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000"
).replace(/\/$/, "");

const API_URL = `${API_BASE_URL}/api`;

async function authRequest(path, payload) {
  const response = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload),
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.error || "Authentication request failed.");
  }

  return data;
}

export function loginUser(email, password) {
  return authRequest("/auth/login", {email, password});
}

export function registerUser(name, email, password) {
  return authRequest("/auth/register", {name, email, password});
}
