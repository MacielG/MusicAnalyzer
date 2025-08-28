"""Visualização do frontend Streamlit para MusicAnalyzer.

Arquivo limpo para evitar erros de importação devido a conteúdo inválido.
"""

import os
import time
from typing import Optional

import requests
import streamlit as st

API_BASE = os.environ.get("MUSIC_ANALYZER_API", "http://localhost:8000/api/v1")


def poll_analysis(track_id: int, timeout: int = 600, poll_interval: float = 2.0) -> Optional[dict]:
    """Faz polling no endpoint /tracks/{id} até que a análise esteja completa ou haja timeout."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(f"{API_BASE}/tracks/{track_id}", timeout=5)
        except Exception:
            time.sleep(poll_interval)
            continue

        if r.status_code == 200:
            data = r.json()
            status = data.get("status")
            if status == "completed" and data.get("analysis"):
                return data["analysis"]
            if status == "failed":
                return {"error": "Processamento falhou no backend"}

        time.sleep(poll_interval)

    return {"error": "Timeout ao aguardar análise"}


def _render_waveform(path: str) -> None:
    try:
        import librosa
        import matplotlib.pyplot as plt
        import numpy as np

        y, sr = librosa.load(path, sr=None)
        fig, ax = plt.subplots(figsize=(8, 2))
        times = np.linspace(0, len(y) / sr, num=len(y))
        ax.plot(times, y, linewidth=0.5)
        ax.set_xlabel("s")
        ax.set_yticks([])
        st.pyplot(fig)
    except Exception:
        st.warning("Não foi possível renderizar forma de onda (libs ausentes)")


def viewer_view() -> None:
    st.title("MusicAnalyzer — Visualização")

    track_id = st.text_input("ID da track (fornecido após upload)")
    if not track_id:
        st.info("Insira o ID da track gerado no upload para ver a análise")
        return

    try:
        track_id_int = int(track_id)
    except Exception:
        st.error("ID inválido")
        return

    if st.button("Consultar análise"):
        with st.spinner("Aguardando análise..."):
            analysis = poll_analysis(track_id_int)
            if not analysis:
                st.error("Nenhum dado retornado")
                return
            if analysis.get("error"):
                st.error(analysis["error"])
                return

            st.subheader("Resultado da Análise")
            st.json(analysis)

            stems = analysis.get("stems") or analysis.get("stem_paths") or []
            if stems:
                st.subheader("Stems")
                for s in stems:
                    if os.path.exists(s):
                        st.audio(s)
                        _render_waveform(s)

            # Mostrar tabs (se vieram da análise)
            tabs = analysis.get('tabs') or {}
            if tabs:
                st.subheader('Tablaturas geradas')
                for instr, tabtxt in tabs.items():
                    st.markdown(f"**{instr.capitalize()}**")

                    # mostrar texto em bloco de código para preservar alinhamento
                    def _render_tab_text(tabstr, instr):
                        # if multiline, just render in code block
                        if '\n' in tabstr:
                            st.code(tabstr)
                            return
                        # try to split by '-' produced by format_tab_line
                        parts = tabstr.split('-')
                        # determine string names
                        if instr == 'guitar':
                            names = ['e', 'B', 'G', 'D', 'A', 'E']
                        elif instr == 'bass':
                            names = ['G', 'D', 'A', 'E']
                        elif instr == 'ukulele':
                            names = ['A', 'E', 'C', 'G']
                        else:
                            names = []

                        # if parts length matches expected strings, render prettified
                        if names and len(parts) == len(names):
                            lines = []
                            for name, part in zip(names, parts):
                                lines.append(f"{name} | {part} |")
                            st.code('\n'.join(lines))
                        else:
                            # fallback: show raw
                            st.code(tabstr)

                    try:
                        _render_tab_text(str(tabtxt), instr)
                    except Exception:
                        st.text(str(tabtxt))

            # Extrair e sanitizar símbolos de acordes
            chords = analysis.get("chords") or []

            def _extract_chord_symbol(item):
                # item may be tuple/list, or a string like "(0.0, 'Cpedal')" or simple "Cmaj7"
                import ast, re
                try:
                    if isinstance(item, (list, tuple)) and len(item) > 1:
                        cand = item[1]
                    else:
                        cand = item

                    if isinstance(cand, str):
                        s = cand.strip()
                        if s.startswith('(') and s.endswith(')'):
                            try:
                                t = ast.literal_eval(s)
                                if isinstance(t, (list, tuple)) and len(t) > 1:
                                    cand = t[1]
                            except Exception:
                                pass
                        # regex to find chord-like token starting with A-G
                        m = re.search(r"[A-G][#b]?[a-zA-Z0-9_\+\-]*(?:\/[A-G][#b]?[0-9]*)?", str(cand))
                        if m:
                            return m.group(0)
                        return str(cand).strip(" \"'()")
                    return str(cand)
                except Exception:
                    return str(item)

            symbols = [_extract_chord_symbol(c) for c in chords]

            if symbols:
                st.subheader("Acordes / Cifras")
                # mostrar símbolos detectados
                st.write("Símbolos detectados:", symbols)

                # tentar gerar voicings a partir dos símbolos (pegar primeiro 12)
                try:
                    from src.core.voicings import generate_voicings
                    subset = symbols[:12]
                    voicings = generate_voicings(subset, instrument="guitar")
                    for v in voicings:
                        lbl = v.get('symbol') or 'desconhecido'
                        st.markdown(f"**{lbl}**")
                        diag = v.get("diagram")
                        if isinstance(diag, str):
                            st.code(diag)
                except Exception:
                    st.warning("Não foi possível gerar voicings (módulos do core ausentes)")
            else:
                st.info("Nenhuma informação de acordes encontrada na análise")

            # Mostrar chord_forms (sanitizando chaves)
            chord_forms = analysis.get('chord_forms') or {}
            if chord_forms:
                st.subheader('Formas de acordes (dinâmicas)')
                for raw_k, forms in chord_forms.items():
                    k = _extract_chord_symbol(raw_k)
                    st.markdown(f"**{k}** :")
                    if isinstance(forms, (list, tuple)):
                        for f in forms:
                            st.text(f)
                    else:
                        st.text(str(forms))

            # Mostrar melodia (frases) de forma legível
            melody = analysis.get('melody') or {}
            if melody:
                st.subheader('Melodia (resumo)')
                st.write({k: melody.get(k) for k in ('range', 'average_pitch', 'key', 'mode', 'note_count', 'duration_avg') if melody.get(k) is not None})
                phrases = melody.get('phrases') or []
                if phrases:
                    st.write('Frases detectadas:')
                    import re
                    def _note_name_from_repr(nrepr):
                        # handle strings like "<music21.note.Note C>" or already a Note object
                        try:
                            if isinstance(nrepr, str):
                                m = re.search(r"[A-G][#b]?[0-9]*", nrepr)
                                return m.group(0) if m else nrepr
                            # fallback
                            return str(nrepr)
                        except Exception:
                            return str(nrepr)

                    for i, ph in enumerate(phrases):
                        names = []
                        for n in ph:
                            names.append(_note_name_from_repr(n))
                        st.text(f"Frase {i+1}: " + ", ".join(names))

            # Análise detalhada de harmonia (timeline + estatísticas) — usa MIDI se disponível
            midi_candidates = analysis.get('midi') or analysis.get('midi_path') or analysis.get('midi_paths') or analysis.get('transcription_midi') or analysis.get('midi_files')
            if midi_candidates:
                # normalizar para lista
                if isinstance(midi_candidates, str):
                    midi_files = [midi_candidates]
                elif isinstance(midi_candidates, (list, tuple)):
                    midi_files = list(midi_candidates)
                else:
                    midi_files = []

                try:
                    from src.core.audio_processor import extract_harmony_detailed, compute_chord_statistics
                    with st.spinner('Extraindo harmonia detalhada...'):
                        events = extract_harmony_detailed(midi_files)
                        stats = compute_chord_statistics(events)

                    st.subheader('Harmonia detalhada')
                    if events:
                        st.write('Eventos (offset quarters, offset seconds, duration seconds, symbol):')
                        # exibir tabela mínima
                        table = []
                        for e in events:
                            table.append({
                                'offset_q': e.get('offset_q'),
                                'offset_s': e.get('offset_s'),
                                'duration_s': e.get('duration_s'),
                                'symbol': e.get('symbol')
                            })
                        st.table(table)
                    else:
                        st.info('Nenhum evento de acorde extraído do(s) MIDI(s) fornecido(s)')

                    st.write('Contagens por acorde:')
                    st.write(stats.get('counts', {}))
                except Exception:
                    st.warning('Não foi possível executar extração detalhada de harmonia (dependências ausentes)')
            else:
                st.info('Arquivo(s) MIDI não disponíveis na análise para extrair timeline detalhada')
