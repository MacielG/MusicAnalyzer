# MusicAnalyzer

Ferramenta de código aberto para análise musical, que separa áudio em stems, transcreve notas em MIDI e gera cifras para violão.

## Funcionalidades

- Separação de stems (vocais, acompanhamento) com Spleeter.
- Transcrição de notas em MIDI com Basic Pitch.
- Geração de cifras e dedilhados com Music21.
- Interface web com Streamlit.
- API RESTful com FastAPI.
- Processamento assíncrono com Celery e Redis.
- Banco de dados PostgreSQL para metadados.
- Detecção de BPM e análise harmônica aprimorada.

## Requisitos

- Arch Linux atualizado
- Python 3.8+
- Dependências: `python`, `python-pip`, `ffmpeg`, `git`, `postgresql`, `redis`, `podman`
- Hardware: i7 de 2ª geração, 12 GB de RAM (GPU opcional)

## Instalação

Consulte [INSTALL.md](INSTALL.md) para instruções detalhadas.

## Uso

1. Ative o ambiente virtual: `source music_analyzer_env/bin/activate`
2. Inicie os serviços: `podman-compose up`
3. Acesse a interface: `streamlit run src/ui/app.py`
4. Acesse a API: `http://localhost:8000/docs`

## Contribuição

Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para diretrizes de contribuição.

## Licença

MIT License