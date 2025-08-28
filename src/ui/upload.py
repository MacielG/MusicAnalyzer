import streamlit as st
import requests
import os

API_BASE = os.environ.get('MUSIC_ANALYZER_API', 'http://localhost:8000/api/v1')

def upload_view():
    st.title('MusicAnalyzer — Upload')
    uploaded_file = st.file_uploader('Carregar Áudio (MP3/WAV/FLAC)', type=['mp3', 'wav', 'flac'])
    if not uploaded_file:
        return

    st.write(f'Arquivo selecionado: {uploaded_file.name}')
    if st.button('Enviar para processamento'):
        files = {'file': (uploaded_file.name, uploaded_file.getbuffer(), uploaded_file.type)}
        try:
            r = requests.post(f"{API_BASE}/tracks", files=files, timeout=30)
            r.raise_for_status()
            data = r.json()
            st.success(f"Upload OK — track_id={data.get('id')}")
            st.info('Vá para a aba Visualização para verificar o resultado quando pronto')
        except Exception as e:
            st.error(f'Erro ao enviar arquivo: {e}')
