import { useState, useEffect } from "react";
import "./App.css";
import {
  checkBackendConnection,
  getChapters,
  getTextbookContent,
  generateAI,
} from "./api";

function App() {
  const [selectedClass, setSelectedClass] = useState(null);
  const [language, setLanguage] = useState("English");
  const [selectedSubject, setSelectedSubject] = useState(null);
  const [chapters, setChapters] = useState([]);
  const [selectedChapter, setSelectedChapter] = useState("");
  const [lessonContent, setLessonContent] = useState(null);
  const [backendStatus, setBackendStatus] = useState("Checking backend...");
  const [loadingChapters, setLoadingChapters] = useState(false);
  const [loadingContent, setLoadingContent] = useState(false);
  const [error, setError] = useState("");

  // AI states
  const [aiResult, setAiResult] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [aiQuestion, setAiQuestion] = useState("");
  const [teacherExplanation, setTeacherExplanation] = useState("");

  const subjects = [
    { en: "Mathematics", kn: "ಗಣಿತ" },
    { en: "Science", kn: "ವಿಜ್ಞಾನ" },
    { en: "English", kn: "ಇಂಗ್ಲಿಷ್" },
    { en: "Social Science", kn: "ಸಮಾಜ ವಿಜ್ಞಾನ" },
    { en: "Kannada", kn: "ಕನ್ನಡ" },
    { en: "Hindi", kn: "ಹಿಂದಿ" },
  ];

  const text = {
    English: {
      welcome: "Welcome to Digital Learning for Rural Schools!",
      heading: "Learn Anytime, Anywhere",
      chooseClass: "Choose Your Class",
      chooseLanguage: "Choose Your Language",
      chooseSubject: "Choose a Subject",
      chooseChapter: "Choose a Chapter",
      lesson: "Textbook Content",
      back: "Back",
      selectChapter: "Select a chapter",
      loading: "Loading...",
      noChapters: "No identified chapters available for this subject.",
      noContent: "No textbook content found for this chapter.",
    },
    Kannada: {
      welcome: "ಗ್ರಾಮೀಣ ಶಾಲೆಗಳ ಡಿಜಿಟಲ್ ಕಲಿಕೆಗೆ ಸ್ವಾಗತ!",
      heading: "ಎಲ್ಲಿಯಾದರೂ, ಯಾವಾಗ ಬೇಕಾದರೂ ಕಲಿಯಿರಿ",
      chooseClass: "ನಿಮ್ಮ ತರಗತಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
      chooseLanguage: "ನಿಮ್ಮ ಭಾಷೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
      chooseSubject: "ವಿಷಯವನ್ನು ಆಯ್ಕೆಮಾಡಿ",
      chooseChapter: "ಪಾಠವನ್ನು ಆಯ್ಕೆಮಾಡಿ",
      lesson: "ಪಠ್ಯಪುಸ್ತಕದ ವಿಷಯ",
      back: "ಹಿಂದಕ್ಕೆ",
      selectChapter: "ಪಾಠವನ್ನು ಆಯ್ಕೆಮಾಡಿ",
      loading: "ಲೋಡ್ ಆಗುತ್ತಿದೆ...",
      noChapters: "ಈ ವಿಷಯಕ್ಕೆ ಗುರುತಿಸಲಾದ ಪಾಠಗಳು ಲಭ್ಯವಿಲ್ಲ.",
      noContent: "ಈ ಪಾಠಕ್ಕೆ ಪಠ್ಯಪುಸ್ತಕದ ವಿಷಯ ಲಭ್ಯವಿಲ್ಲ.",
    },
  };

  const t = text[language];

  useEffect(() => {
    checkBackendConnection()
      .then(() => setBackendStatus("Backend connected"))
      .catch(() => setBackendStatus("Backend not connected"));
  }, []);

  useEffect(() => {
    if (!selectedSubject) return;

    let cancelled = false;

    async function fetchChapters() {
      setLoadingChapters(true);
      setChapters([]);
      setSelectedChapter("");
      setLessonContent(null);
      setAiResult(null);
      setError("");

      try {
        const data = await getChapters(selectedSubject.en, language);
        if (!cancelled) {
          setChapters(
            data.filter(
              (chapter) =>
                chapter &&
                chapter.trim().toLowerCase() !== "not identified"
            )
          );
        }
      } catch (err) {
        if (!cancelled) {
          setError("Failed to load chapters. Check the backend connection.");
        }
      } finally {
        if (!cancelled) setLoadingChapters(false);
      }
    }

    fetchChapters();
    return () => {
      cancelled = true;
    };
  }, [selectedSubject, language]);

  useEffect(() => {
    if (!selectedSubject || !selectedChapter) return;

    let cancelled = false;

    async function fetchContent() {
      setLoadingContent(true);
      setLessonContent(null);
      setAiResult(null);
      setAiError("");
      setError("");

      try {
        const data = await getTextbookContent(
          selectedSubject.en,
          selectedChapter,
          language
        );
        if (!cancelled) setLessonContent(data.content);
      } catch (err) {
        if (!cancelled) setError("Failed to load textbook content.");
      } finally {
        if (!cancelled) setLoadingContent(false);
      }
    }

    fetchContent();
    return () => {
      cancelled = true;
    };
  }, [selectedSubject, selectedChapter, language]);

  function goHome() {
    setSelectedClass(null);
    setSelectedSubject(null);
    setSelectedChapter("");
    setChapters([]);
    setLessonContent(null);
    setAiResult(null);
    setError("");
    setAiError("");
  }

  function cleanText(value) {
  if (language !== "English") return value;

  // Remove stray Kannada and Hindi characters from English text
  return value
    .replace(/[\u0C80-\u0CFF]/g, "")
    .replace(/[\u0900-\u097F]/g, "");
}

function renderContent(content) {
  if (content == null) return "";

  if (typeof content === "string") {
    return cleanText(content);
  }

  if (Array.isArray(content)) {
    return content
      .map((item) =>
        typeof item === "string"
          ? cleanText(item)
          : JSON.stringify(item, null, 2)
      )
      .join("\n\n");
  }

  if (typeof content === "object") {
    return JSON.stringify(content, null, 2);
  }

  return String(content);
}

  // Run AI feature using the backend
  async function runAI(feature) {
    setAiLoading(true);
    setAiResult(null);
    setAiError("");

    const payload = {
      class_name: "Class 6",
      subject: selectedSubject.en,
      chapter: selectedChapter,
      language,
      medium: language === "Kannada" ? "Kannada Medium" : "English Medium",
      interface_language: language,
      format: "Detailed",
      question:
        feature === "explain"
          ? aiQuestion || `Explain ${selectedChapter} in simple words with examples.`
          : feature === "question-paper"
          ? `Create a ${selectedChapter} question paper.`
          : "",
      difficulty: "Easy",
      number_of_questions: 5,
      total_marks: 20,
      question_type: "Mixed",
      include_answer_key: true,
      topic: selectedChapter,
      explanation: feature === "teaching-feedback" ? teacherExplanation : "",
      activity_type: "Group Activity",
    };

    try {
      const data = await generateAI(feature, payload);
      setAiResult(data);
    } catch (err) {
      setAiError("AI request failed. Please check that the backend is running.");
    } finally {
      setAiLoading(false);
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Rural Learning Platform</h1>
        <p>{t.welcome}</p>
      </header>

      <main className="content">
        <h2>{t.heading}</h2>

        {/* Language selection */}
        <section className="panel">
          <h3>{t.chooseLanguage}</h3>
          <button
            className={language === "English" ? "active" : ""}
            onClick={() => setLanguage("English")}
          >
            English
          </button>
          <button
            className={language === "Kannada" ? "active" : ""}
            onClick={() => setLanguage("Kannada")}
          >
            ಕನ್ನಡ
          </button>
        </section>

        {/* Class selection */}
        {!selectedClass && (
          <section className="panel">
            <h3>{t.chooseClass}</h3>
            <div className="cards">
              <button className="class-card" onClick={() => setSelectedClass(6)}>
                Class 6
              </button>
            </div>
          </section>
        )}

        {/* Subject selection */}
        {selectedClass && !selectedSubject && (
          <section className="panel">
            <h3>
              Class {selectedClass} — {t.chooseSubject}
            </h3>
            <div className="cards">
              {subjects.map((subject) => (
                <button
                  className="subject-card"
                  key={subject.en}
                  onClick={() => {
                    setSelectedSubject(subject);
                    setError("");
                  }}
                >
                  {language === "English" ? subject.en : subject.kn}
                </button>
              ))}
            </div>
            <button className="back" onClick={goHome}>
              {t.back}
            </button>
          </section>
        )}

        {/* Chapter selection and learning tools */}
        {selectedSubject && (
          <section className="panel">
            <h3>
              {language === "English" ? selectedSubject.en : selectedSubject.kn}
            </h3>
            <h4>{t.chooseChapter}</h4>

            {loadingChapters ? (
              <p>{t.loading}</p>
            ) : chapters.length > 0 ? (
              <select
                value={selectedChapter}
                onChange={(e) => {
                  setSelectedChapter(e.target.value);
                  setAiResult(null);
                  setAiError("");
                }}
              >
                <option value="">{t.selectChapter}</option>
                {chapters.map((chapter) => (
                  <option key={chapter} value={chapter}>
                    {chapter}
                  </option>
                ))}
              </select>
            ) : (
              <p>{t.noChapters}</p>
            )}

            {loadingContent && <p>{t.loading}</p>}
            {error && <p className="error">{error}</p>}

            {selectedChapter && !loadingContent && lessonContent != null && (
              <>
                {/* Textbook content */}
                <div className="lesson-content">
                  <h4>{selectedChapter}</h4>
                  <a
                  href="https://ncert.nic.in/textbook/pdf/fecu101.pdf"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="textbook-link"
                  >
                    Open Original Science Textbook
                </a>
                  {renderContent(lessonContent).trim() ? (
                    <pre>{renderContent(lessonContent)}</pre>
                  ) : (
                    <p>{t.noContent}</p>
                  )}
                </div>

                {/* AI Learning Features */}
                <div className="panel">
                  <h3>AI Learning Tools</h3>

                  <div className="cards">
                    <button onClick={() => runAI("notes")}>AI Notes</button>
                    <button onClick={() => runAI("explain")}>AI Explain</button>
                    <button onClick={() => runAI("question-paper")}>
                      AI Question Paper
                    </button>
                    <button onClick={() => runAI("teaching-feedback")}>
                      AI Teaching Feedback
                    </button>
                    <button onClick={() => runAI("classroom-activity")}>
                      AI Classroom Activity
                    </button>
                  </div>

                  {aiLoading && <p>Generating AI content, please wait...</p>}
                  {aiError && <p className="error">{aiError}</p>}

                 {aiResult && (
  <div className="lesson-content ai-result">
    <h3>AI Learning Material</h3>

    {Object.entries(aiResult).map(([key, value]) => {
      if (key === "language") return null;

      return (
        <div key={key} className="ai-section">
          <h4>
            {key
              .replace(/_/g, " ")
              .replace(/\b\w/g, (letter) => letter.toUpperCase())}
          </h4>

          <div className="ai-text">
            {typeof value === "string"
              ? renderContent(value)
              : renderContent(value)}
          </div>
        </div>
      );
    })}
  </div>
)}
                </div>
              </>
            )}

            <button
              className="back"
              onClick={() => {
                setSelectedSubject(null);
                setSelectedChapter("");
                setChapters([]);
                setLessonContent(null);
                setAiResult(null);
                setAiError("");
                setError("");
              }}
            >
              {t.back}
            </button>
          </section>
        )}

        <footer>
          <p>Quality education for every student.</p>
          <p className="backend-status">Backend status: {backendStatus}</p>
        </footer>
      </main>
    </div>
  );
}

export default App;