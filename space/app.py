"""MusicAnalyzer ao vivo - app do Space (Hugging Face, tier gratuito).
CONTROLE DE VOLUME desde o nascimento: audio/MIDI de ate 15 MB; fila do
Gradio (1 processamento por vez, maximo de 20 na fila). O processamento
pesado de audio (Spleeter/Basic Pitch) NAO roda aqui: o teste ao vivo
recebe os MIDIs (melodia + acompanhamento) e devolve o arranjo (MusicXML
+ tablatura). Quem tem o audio usa o pipeline completo local (README).
"""
import gradio as gr
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src.core.arranjo import ler_melodia, grade_acordes, gerar_tablatura, montar_arranjo

MAX_MB = 15

def processar(melodia_midi, acomp_midi):
    for f in (melodia_midi, acomp_midi):
        if f is None: return None, "Envie os dois MIDIs (melodia e acompanhamento)."
        if os.path.getsize(f.name) > MAX_MB * 1024 * 1024: return None, f"Arquivo acima de {MAX_MB} MB."
    mel = ler_melodia(melodia_midi.name)
    grade = grade_acordes(acomp_midi.name)
    tab = gerar_tablatura(mel)
    sc = montar_arranjo(mel, grade)
    out = "/tmp/arranjo.musicxml"; sc.write('musicxml', out)
    linhas = {}
    for e in tab:
        linhas.setdefault(e['inicio'], []).append(e)
    texto = "\n".join(f"beat {e['inicio']:.0f}: {e['nome']} - corda {e['corda']}, casa {e['casa']} ({e['ritmo']})"
                      for e in tab if e['corda'])
    return out, f"{len(mel)} notas | grade: {', '.join(g['acorde'] or '-' for g in grade)}\n\n{texto}"

demo = gr.Interface(fn=processar,
                    inputs=[gr.File(label="MIDI da melodia (vocal)"), gr.File(label="MIDI do acompanhamento")],
                    outputs=[gr.File(label="Partitura (MusicXML)"), gr.Textbox(label="Tablatura com ritmo", lines=12)],
                    title="MusicAnalyzer - arranjo a partir dos MIDIs",
                    description=f"Teste gratuito com limites: ate {MAX_MB} MB por arquivo, fila publica (1 por vez).")
if __name__ == "__main__":
    demo.queue(max_size=20, default_concurrency_limit=1).launch()
