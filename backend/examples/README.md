# Exemplos de teste

Use qualquer PDF ou imagem com texto em Chinês.

Sugestões rápidas:

1. Baixe um PDF público com caracteres CJK (ex.: documento de manual em Chinês).
2. Converta uma página para imagem (PNG/JPG).
3. Faça upload pelo front-end ou via `curl`:

```bash
curl -F "file=@/caminho/para/arquivo.pdf" http://localhost:8000/api/process
```

Se quiser testar sem OCR real, configure `LIBRETRANSLATE_URL` e rode normalmente.
