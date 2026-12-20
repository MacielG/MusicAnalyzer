# MusicAnalyzer

Ferramenta de código aberto para análise musical, que **separa áudio em stems, transcreve notas em MIDI e gera cifras para violão**.

## Funcionalidades

- Separação de stems (vocais, acompanhamento) com Spleeter.
- Transcrição de notas em MIDI com Basic Pitch.
- Geração de cifras e dedilhados com Music21.
- Interface web com Streamlit.
- API RESTful com FastAPI.
- Processamento assíncrono com Celery e Redis.
- Banco de dados PostgreSQL para metadados.
- Detecção de BPM e análise harmônica.

## Estrutura do projeto

```
src/
├── api/          # API FastAPI
├── core/         # Núcleo de análise (stems, transcrição, cifras)
├── monitoring/   # Monitoramento
├── tasks/        # Tarefas assíncronas (Celery)
└── ui/           # Interface Streamlit
tests/            # Testes automatizados
docs/             # Documentação detalhada (README completo e INSTALL)
```

## Requisitos

- Python >=3.10, <3.12 (gerenciado com Poetry)
- ffmpeg, PostgreSQL, Redis
- Podman/podman-compose para os serviços

Dependências principais: librosa, soundfile, music21, FastAPI, Streamlit, Celery, SQLAlchemy.

## Instalação e uso

As instruções detalhadas estão em **[docs/INSTALL.md](docs/INSTALL.md)** e a documentação completa em **[docs/README.md](docs/README.md)**. Resumo:

1. Instale as dependências: `poetry install`
2. Suba os serviços: `podman-compose up`
3. Interface: `streamlit run src/ui/app.py`
4. API: `http://localhost:8000/docs`

## Estado do projeto

Projeto open source em evolução, desenvolvido e testado em Arch Linux. A suíte de testes roda com pytest.

## Licença

MIT — veja [LICENSE](LICENSE).
