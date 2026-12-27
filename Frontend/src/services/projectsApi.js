const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000"
).replace(/\/$/, "");

const API_URL = `${API_BASE_URL}/api`;

async function request(path, options = {}) {
  const token = localStorage.getItem("afaqToken");
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      ...options.headers,
      ...(token ? {Authorization: `Bearer ${token}`} : {}),
    },
  });
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.error || "The request could not be completed.");
  }

  return data;
}

export function getProjects() {
  return request("/projects");
}

export function getProject(projectId) {
  return request(`/projects/${encodeURIComponent(projectId)}`);
}
