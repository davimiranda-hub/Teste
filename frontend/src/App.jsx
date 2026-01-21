import React, { useMemo, useRef, useState } from "react";

const languageOptions = [
  { value: "auto", label: "Auto" },
  { value: "zh-Hans", label: "Chinês Simplificado (zh-Hans)" },
  { value: "zh-Hant", label: "Chinês Tradicional (zh-Hant)" },
  { value: "ja", label: "Japonês" },
  { value: "ko", label: "Coreano" },
  { value: "en", label: "Inglês" }
];

const translationModes = [
  { value: "literal", label: "Tradução literal" },
  { value: "natural", label: "Tradução natural" }
];

export default function App() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const [languageHint, setLanguageHint] = useState("auto");
  const [translationMode, setTranslationMode] = useState("natural");
  const [progress, setProgress] = useState(0);
  const abortRef = useRef(null);
  const canvasRef = useRef(null);
  const imageRef = useRef(null);

  const blocksForPreview = useMemo(() => {
    if (!result?.pages?.length) return [];
    return result.pages[0].blocks || [];
  }, [result]);

  const handleFileChange = (event) => {
    const selected = event.target.files[0];
    if (selected) {
      setFile(selected);
      setResult(null);
      setError("");
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    const dropped = event.dataTransfer.files[0];
    if (dropped) {
      setFile(dropped);
      setResult(null);
      setError("");
    }
  };

  const handleDragOver = (event) => {
    event.preventDefault();
  };

  const handleProcess = async () => {
    if (!file) return;
    setStatus("processing");
    setProgress(0);
    setError("");
    setResult(null);

    const formData = new FormData();
    formData.append("file", file);
    if (languageHint !== "auto") {
      formData.append("language_hint", languageHint);
    }
    formData.append("translation_mode", translationMode);
    formData.append("preprocess", "true");
    formData.append("return_preview", "true");

    const controller = new AbortController();
    abortRef.current = controller;

    const progressInterval = setInterval(() => {
      setProgress((value) => (value < 90 ? value + 5 : value));
    }, 400);

    try {
      const response = await fetch("/api/process", {
        method: "POST",
        body: formData,
        signal: controller.signal
      });
      if (!response.ok) {
        throw new Error("Falha ao processar documento.");
      }
      const data = await response.json();
      setResult(data);
      setProgress(100);
      setStatus("done");
    } catch (err) {
      if (err.name !== "AbortError") {
        setError(err.message);
        setStatus("error");
      } else {
        setStatus("idle");
      }
    } finally {
      clearInterval(progressInterval);
    }
  };

  const handleCancel = () => {
    abortRef.current?.abort();
    setStatus("idle");
    setProgress(0);
  };

  const handleExport = async (format) => {
    if (!result?.document_id) return;
    const response = await fetch(`/api/export/${result.document_id}/${format}`);
    if (!response.ok) {
      setError("Falha ao exportar arquivo.");
      return;
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${result.filename}.${format}`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const drawPreview = () => {
    const canvas = canvasRef.current;
    const img = imageRef.current;
    if (!canvas || !img) return;

    canvas.width = img.clientWidth;
    canvas.height = img.clientHeight;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const scaleX = img.clientWidth / (result?.pages?.[0]?.width || img.naturalWidth);
    const scaleY = img.clientHeight / (result?.pages?.[0]?.height || img.naturalHeight);

    ctx.strokeStyle = "rgba(0, 132, 255, 0.8)";
    ctx.lineWidth = 2;
    blocksForPreview.forEach((block) => {
      ctx.strokeRect(
        block.bbox.x0 * scaleX,
        block.bbox.y0 * scaleY,
        (block.bbox.x1 - block.bbox.x0) * scaleX,
        (block.bbox.y1 - block.bbox.y0) * scaleY
      );
    });
  };

  const previewUrl = result?.pages?.[0]?.image_data_url || (file ? URL.createObjectURL(file) : null);

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>DocBridge OCR</h1>
          <p>OCR e tradução de documentos com foco em Chinês.</p>
        </div>
        <div className="controls">
          <label>
            Idioma
            <select value={languageHint} onChange={(event) => setLanguageHint(event.target.value)}>
              {languageOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Tradução
            <select value={translationMode} onChange={(event) => setTranslationMode(event.target.value)}>
              {translationModes.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </header>

      <section className="upload" onDrop={handleDrop} onDragOver={handleDragOver}>
        <input id="file" type="file" onChange={handleFileChange} accept=".pdf,.png,.jpg,.jpeg,.webp" />
        <label htmlFor="file">
          {file ? `Arquivo: ${file.name}` : "Arraste e solte ou clique para selecionar"}
        </label>
        <div className="actions">
          <button onClick={handleProcess} disabled={!file || status === "processing"}>
            Processar
          </button>
          <button onClick={handleCancel} disabled={status !== "processing"}>
            Cancelar
          </button>
          <button onClick={() => handleExport("txt")} disabled={!result}>
            Exportar TXT
          </button>
          <button onClick={() => handleExport("docx")} disabled={!result}>
            Exportar DOCX
          </button>
        </div>
        {status === "processing" && (
          <div className="progress">
            <div className="progress-bar" style={{ width: `${progress}%` }} />
          </div>
        )}
        {error && <p className="error">{error}</p>}
      </section>

      <section className="panels">
        <div className="panel">
          <h2>Visualização</h2>
          {previewUrl ? (
            <div className="preview" onLoad={drawPreview}>
              <img
                ref={imageRef}
                src={previewUrl}
                alt="Pré-visualização"
                onLoad={drawPreview}
              />
              <canvas ref={canvasRef} className="overlay" />
            </div>
          ) : (
            <p className="placeholder">Nenhuma pré-visualização disponível.</p>
          )}
          <div className="meta">
            <p>Idioma detectado: {result?.detected_language || "-"}</p>
            <p>Blocos OCR: {blocksForPreview.length}</p>
          </div>
        </div>
        <div className="panel">
          <h2>Texto extraído</h2>
          <textarea
            value={result?.pages?.map((page) => page.text).join("\n\n") || ""}
            onChange={() => {}}
            placeholder="Texto extraído aparecerá aqui."
          />
        </div>
        <div className="panel">
          <h2>Tradução</h2>
          <textarea
            value={result?.translation?.blocks?.map((block) => block.translated).join("\n\n") || ""}
            onChange={() => {}}
            placeholder="Tradução aparecerá aqui."
          />
        </div>
      </section>

      <section className="history">
        <h3>Histórico (local)</h3>
        <HistoryList result={result} />
      </section>
    </div>
  );
}

function HistoryList({ result }) {
  const [history, setHistory] = useState(() => {
    const raw = localStorage.getItem("docbridge-history");
    return raw ? JSON.parse(raw) : [];
  });

  React.useEffect(() => {
    if (!result) return;
    const next = [
      {
        id: result.document_id,
        filename: result.filename,
        language: result.detected_language,
        createdAt: new Date().toISOString()
      },
      ...history
    ].slice(0, 5);
    setHistory(next);
    localStorage.setItem("docbridge-history", JSON.stringify(next));
  }, [result]);

  if (!history.length) {
    return <p className="placeholder">Sem documentos recentes.</p>;
  }

  return (
    <ul>
      {history.map((item) => (
        <li key={item.id}>
          <strong>{item.filename}</strong>
          <span>{item.language}</span>
          <em>{new Date(item.createdAt).toLocaleString("pt-BR")}</em>
        </li>
      ))}
    </ul>
  );
}
