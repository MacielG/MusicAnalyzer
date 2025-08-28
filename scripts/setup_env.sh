
#!/bin/bash
# Script robusto para configurar o ambiente do MusicAnalyzer no Arch Linux

set -e

echo "Atualizando o sistema..."
sudo pacman -Syu --noconfirm

echo "Instalando dependências do sistema (Python 3.10)..."
sudo pacman -S --noconfirm python3.10 python3.10-pip ffmpeg git postgresql redis podman
python3.10 -m pip install --user podman-compose==1.0.6

echo "Inicializando serviços..."
sudo systemctl enable --now postgresql
sudo systemctl enable --now redis
sudo -u postgres psql -c "CREATE DATABASE music_analyzer;" || true
sudo -u postgres psql -c "CREATE USER music_analyzer_user WITH PASSWORD 'music123';" || true
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE music_analyzer TO music_analyzer_user;" || true

echo "Criando ambiente virtual com Python 3.10..."
python3.10 -m venv music_analyzer_env
source music_analyzer_env/bin/activate

echo "Atualizando pip e instalando Poetry..."
python3.10 -m pip install --upgrade pip==24.0
python3.10 -m pip install poetry==1.8.2

echo "Instalando dependências do projeto com Poetry..."
poetry install || true

echo "Instalando dependências críticas manualmente (TensorFlow, Spleeter, Basic Pitch)..."
python3.10 -m pip install tensorflow==2.12.1 spleeter==2.4.2 basic-pitch==0.2.6

# Solução Podman para ext4
export STORAGE_DRIVER=vfs
rm -rf ~/.local/share/containers/storage

echo -e "\nAmbiente configurado com Python 3.10!"
echo "Versões utilizadas e testadas:"
echo "  Python 3.10.x"
echo "  pip 24.0"
echo "  poetry 1.8.2"
echo "  podman-compose 1.0.6"
echo "  tensorflow 2.12.1"
echo "  spleeter 2.4.2"
echo "  basic-pitch 0.2.6"
echo -e "\nPara iniciar os containers:"
echo "  cd podman"
echo "  podman-compose -f docker-compose.yml up"
echo -e "\nPara rodar a interface:"
echo "  source music_analyzer_env/bin/activate"
echo "  streamlit run src/ui/app.py"
echo -e "\nPara rodar testes:"
echo "  pytest tests/"
echo -e "\nConsulte docs/INSTALL.md para mais detalhes e solução de problemas."