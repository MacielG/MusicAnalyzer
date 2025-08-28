# Instruções de Instalação


## Passo a passo para ambiente Arch Linux

1. **Atualize o sistema:**
   ```bash
   sudo pacman -Syu
   ```

2. **Instale dependências do sistema:**
   ```bash
   sudo pacman -S python python-pip ffmpeg git postgresql redis podman
   pip install podman-compose
   ```

3. **Configure PostgreSQL e Redis:**
   ```bash
   sudo systemctl enable --now postgresql
   sudo systemctl enable --now redis
   sudo -u postgres psql -c "CREATE DATABASE music_analyzer;"
   sudo -u postgres psql -c "CREATE USER music_analyzer_user WITH PASSWORD 'music123';"
   sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE music_analyzer TO music_analyzer_user;"
   ```

4. **Configure o ambiente Python:**
   ```bash
   python -m venv music_analyzer_env
   source music_analyzer_env/bin/activate
   pip install --upgrade pip
   pip install poetry
   poetry install || true
   # Instale dependências problemáticas manualmente
   pip install tensorflow==2.12.1 spleeter==2.4.2 basic-pitch==0.2.6
   ```

5. **Inicie os serviços com Podman:**
   ```bash
   cd podman
   # Se usar sistema de arquivos ext4, use:
   export STORAGE_DRIVER=vfs
   rm -rf ~/.local/share/containers/storage
   podman-compose -f docker-compose.yml up
   ```

6. **Execute a interface Streamlit:**
   ```bash
   source ../music_analyzer_env310/bin/activate
   streamlit run src/ui/app.py
   ```

7. **Acesse a API:**
   - URL: http://localhost:8000/docs

## Testes
```bash
pytest tests/
```

---

## Solução de Problemas Comuns

**Podman erro overlay:**
- Execute: `export STORAGE_DRIVER=vfs && rm -rf ~/.local/share/containers/storage`
- Se persistir, verifique o sistema de arquivos ou use outro diretório para containers.

**Timeout ou erro ao instalar TensorFlow/Spleeter:**
- Tente novamente com: `pip install --no-cache-dir --timeout=120 --retries=5 tensorflow==2.12.1 spleeter==2.4.2 basic-pitch==0.2.6`
- Se a internet for instável, baixe o arquivo manualmente e instale com `pip install /caminho/para/tensorflow*.whl`

**Poetry não instala dependências:**
- Remova dependências problemáticas do `pyproject.toml` e instale via pip.

**pip lento ou travando:**
- Atualize pip: `pip install --upgrade pip`
- Use `--no-cache-dir` para evitar problemas de cache.

**PostgreSQL/Redis não inicializam:**
- Verifique permissões e se os serviços estão ativos: `sudo systemctl status postgresql redis`

---

## Script automatizado
Execute o script abaixo para automatizar toda a configuração:
```bash
chmod +x scripts/setup_env.sh
./scripts/setup_env.sh
```



text### 19. `docs/CONTRIBUTING.md` (Guia de Contribuição)

```markdown
# Como Contribuir

Bem-vindo ao MusicAnalyzer! Agradecemos seu interesse em contribuir. Siga as diretrizes abaixo:

## Configuração do Ambiente

1. Clone o repositório:
   ```
   git clone https://github.com/seu-usuario/music-analyzer.git
   cd MusicAnalyzer

Configure o ambiente (veja INSTALL.md).

Fluxo de Trabalho

Crie uma branch para sua feature:
git checkout -b feature/nova-funcionalidade

Escreva testes com pytest.
Commit suas alterações:
git commit -m "Adiciona nova funcionalidade"

Envie para o repositório:
git push origin feature/nova-funcionalidade

Abra um Pull Request.

Diretrizes de Código

Siga PEP 8 para Python.
Documente funções e módulos.
Adicione testes unitários e de integração.

Issues

Use os templates de issues no repositório.
Descreva o problema ou feature claramente.

Roadmap

Curto prazo: Suporte a mais formatos, dedilhados.
Médio prazo: Análise em tempo real.
Longo prazo: Recomendações musicais.

text## Instruções para Configuração e Execução

1. **Crie a estrutura de pastas**:
   ```
   mkdir -p MusicAnalyzer/{input,output,src/{api,tasks,core,ui},tests,scripts,podman,docs}

Salve os arquivos acima nas respectivas pastas.
Execute o script de configuração:
chmod +x scripts/setup_env.sh
./scripts/setup_env.sh

Inicie os serviços com Podman:
cd podman
podman-compose up

Execute a interface Streamlit:
 music_analyzer_env/bin/activate
streamlit run src/ui/app.py

Acesse a API:

Abra http://localhost:8000/docs no navegador para testar os endpoints.


Testes:
pytest tests/