const API_BASE_URL = "http://127.0.0.1:8000";

export async function checkBackendConnection() {
  const response = await fetch(`${API_BASE_URL}/health`);
  if (!response.ok) throw new Error("Backend connection failed");
  return await response.json();
}

export async function getChapters(subject, language = "English") {
  const params = new URLSearchParams({ subject, language });
  const response = await fetch(
    `${API_BASE_URL}/textbook/chapters?${params.toString()}`
  );

  if (!response.ok) throw new Error("Failed to load chapters");

  const data = await response.json();
  return data.chapters || [];
}

export async function getTextbookContent(subject, chapter, language = "English") {
  const response = await fetch(`${API_BASE_URL}/textbook/content`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      class_name: "Class 6",
      subject,
      chapter,
      language,
      medium: language === "Kannada" ? "Kannada Medium" : "English Medium",
    }),
  });

  if (!response.ok) throw new Error("Failed to load textbook content");
  return await response.json();
}

// AI features
export async function generateAI(feature, payload) {
  const response = await fetch(`${API_BASE_URL}/ai/${feature}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`AI request failed: ${feature}`);
  }

  return await response.json();
}

export default API_BASE_URL;