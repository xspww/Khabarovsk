function apiToken() {
  return document.querySelector('meta[name="cronus-api-token"]')?.content || "";
}

export async function api(path, method = "GET", body) {
  const options = { method, headers: {} };
  const token = apiToken();
  if (token) {
    options.headers["X-Cronus-Token"] = token;
  }
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch("/api" + path, options);
  let payload = {};
  try {
    payload = await response.json();
  } catch (_) {}
  if (!response.ok) {
    throw new Error(payload.detail || payload.msg || response.statusText);
  }
  return payload;
}
