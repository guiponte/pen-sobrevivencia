# Pen de Sobrevivência 🛟

Uma pen USB que funciona **sem internet nem rede móvel**: responde a perguntas de sobrevivência e primeiros socorros com IA local, mostra mapas offline e troca mensagens por rádio **LoRa**.

## O que faz

| Função | Como |
| --- | --- |
| **Perguntar** | Pesquisa em 137 guias (SQLite FTS5) + LLM local (Gemma 3 4B via `llama.cpp`) que responde só com base nos excertos encontrados (RAG) |
| **Triagem de saúde** | Deteta sinais de alarme nas perguntas e indica a urgência antes de a IA responder |
| **Calculadora** | Contas de água, comida, medicação e energia feitas em código, não pela IA |
| **Mapa offline** | MapLibre + PMTiles; Portugal completo e transferência de outros países por zona e nível de detalhe |
| **Mensagens** | Comunicação por LoRa entre pens (fase 2, hardware) |

## Resultados

Avaliação automática com 295 perguntas em 32 temas: **98 % de respostas corretas** (`software/relatorio_avaliacao.md`).

## Arquitetura

```
Browser (web/)  ──HTTP──►  servidor/app.py  ──►  guias.py (SQLite FTS5)
                                │                triagem.py / calculadora.py
                                └──────────────►  ia.py ──► llama-server (Gemma 3 4B, CPU)
                                                  mapas.py ──► PMTiles
```

- **Backend:** Python 3.9+, só biblioteca padrão (sem dependências)
- **IA:** `llama.cpp` (CPU) com modelo GGUF quantizado Q4_K_M
- **Frontend:** HTML/CSS/JS, MapLibre GL, tudo servido localmente
- **Hardware (fases seguintes):** ver `docs/01-arquitetura-componentes-circuitos.pdf`

## Correr no PC

1. Instalar Python 3.9+.
2. Descarregar o [llama.cpp para Windows](https://github.com/ggml-org/llama.cpp/releases) para `software/ia/llama/`.
3. Colocar um modelo GGUF (ex.: `gemma-3-4b-it-Q4_K_M.gguf`) em `software/ia/modelos/`.
4. Colocar um mapa `.pmtiles` em `software/mapa/` (ou transferi-lo pelo botão "Mapas" na página).
5. Executar `software/iniciar.bat` e abrir http://localhost:8000.

Os binários, o modelo (2,4 GB) e o mapa (650 MB) não estão no repositório por serem demasiado grandes.

## Testes

```bash
python software/testar.py      # testa a pesquisa nos guias
python software/avaliacao.py   # avalia as respostas da IA
```

## Documentação

- `docs/01-arquitetura-componentes-circuitos.pdf` — hardware, componentes e circuitos
- `docs/03-roadmap.pdf` — fases de desenvolvimento
- `docs/04-estado-do-projeto.pdf`, `docs/05-estado-do-projeto.pdf` — estado atual

## Licenças de terceiros

O MapLibre GL JS, o PMTiles, as fontes Noto e os ícones do mapa têm licenças próprias: ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Os dados do mapa são © contribuidores do OpenStreetMap.

## ⚠️ Aviso

Muitos guias são ainda rascunhos e **não foram verificados por profissionais de saúde ou de proteção civil**. Não usar como fonte única em emergências reais — ligar sempre 112.
