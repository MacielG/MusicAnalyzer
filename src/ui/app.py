import streamlit as st
from src.ui.upload import upload_view
from src.ui.viewer import viewer_view

st.sidebar.title('MusicAnalyzer')
page = st.sidebar.selectbox('Escolha', ['Upload', 'Visualização'])

if page == 'Upload':
    upload_view()
else:
    viewer_view()