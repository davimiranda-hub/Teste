# DocBridge OCR

Aplicativo web completo para leitura de documentos (PDF e imagens), extração de texto via OCR com foco em Chinês (zh-Hans/zh-Hant) e tradução para PT-BR.

## Stack escolhida (justificativa)

- **Frontend:** React + Vite — simples, rápido para UI com 3 painéis, ótimo para protótipos funcionais.
- **Backend:** FastAPI — API moderna, tipada e rápida para upload/processamento.
- **OCR:** **PaddleOCR** (preferencial para Chinês) com fallback para Tesseract — PaddleOCR tem melhor precisão em CJK e suporte a layout.
- **PDF:** PyMuPDF (renderização e extração nativa de texto).
- **Tradução:** Adaptador plugável (LibreTranslate ou mock).

## Estrutura de pastas

```
backend/
  app/
    main.py
    pipeline.py
    ocr.py
    translation.py
    exporters.py
    models.py
  tests/
  examples/
frontend/
  src/
```

## Funcionalidades entregues

- Upload drag & drop e seleção manual.
- Extração de texto nativa de PDF e OCR com fallback.
- OCR com blocos, confiança e highlight.
- Tradução bloco a bloco (configurável).
- Exportação TXT/DOCX (PDF opcional).
- Histórico simples em localStorage.
- Logs e indicadores de progresso.

## Como rodar (dev)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

> Para usar o LibreTranslate, exporte `LIBRETRANSLATE_URL`, por exemplo:
> `export LIBRETRANSLATE_URL=https://libretranslate.com`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Abra: http://localhost:5173

## Testes

```bash
cd backend
pytest
```

## Exportação

- **TXT:** texto traduzido + original.
- **DOCX:** título, seções por página e tabela lado a lado.
- **PDF:** conteúdo traduzido (básico).

## Limitações conhecidas

- Texto vertical pode não ser interpretado corretamente em OCR.
- Tradução mock não representa qualidade real — configure LibreTranslate ou outro provedor.
- OCR por layout de tabelas é heurístico (depende do motor OCR).

## Melhorias futuras

- Websocket para progresso real.
- Glossário completo com UI.
- Ajustes de pré-processamento configuráveis.
- Suporte a múltiplos motores de tradução.

## Exemplos

Veja `backend/examples/README.md` para instruções de testes com documentos de exemplo.
