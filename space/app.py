"""MusicAnalyzer ao vivo - app do Space (Hugging Face, tier gratuito).

AUTOCONTIDO: este app NAO importa nada do repositorio pai. O modulo
`arranjo.py` (copia de src/core/arranjo.py do projeto MusicAnalyzer)
mora nesta mesma pasta, e o requirements.txt traz tudo o que ele e o
app precisam.

ENTRADA = AUDIO (a especificacao do produto): a pessoa envia A MUSICA
DELA e recebe o arranjo (MusicXML + tablatura de violao com ritmo).
A transcricao do audio e automatica, feita pelo Basic Pitch
(Spotify, modelo ICASSP 2022) sobre a MIX - neste tier gratuito NAO
ha separacao de stems; esse limite esta declarado na tela.

CONTROLE DE VOLUME desde o nascimento: arquivo de ate 15 MB, audio
de ate 90 segundos, fila do Gradio com 1 processamento por vez
(maximo de 20 na fila).
"""
import os
import tempfile

import gradio as gr

from arranjo import gerar_tablatura, grade_acordes, ler_melodia, montar_arranjo

MAX_MB = 15
MAX_SEGUNDOS = 90

_bp_model = None


def _modelo_basic_pitch():
    """Carrega o modelo do Basic Pitch uma unica vez (preguicoso)."""
    global _bp_model
    if _bp_model is None:
        from basic_pitch import ICASSP_2022_MODEL_PATH
        from basic_pitch.inference import Model

        _bp_model = Model(ICASSP_2022_MODEL_PATH)
    return _bp_model


def _duracao_segundos(path):
    import soundfile as sf

    info = sf.info(path)
    return info.frames / float(info.samplerate)


def processar(audio):
    if audio is None:
        return None, "Envie um arquivo de audio (mp3, wav, ogg, m4a...)."
    path = audio if isinstance(audio, str) else audio.name
    if os.path.getsize(path) > MAX_MB * 1024 * 1024:
        return None, f"Arquivo acima de {MAX_MB} MB (limite do teste gratuito)."
    try:
        dur = _duracao_segundos(path)
    except Exception:
        return None, "Nao consegui ler esse audio. Tente wav ou mp3."
    if dur > MAX_SEGUNDOS:
        return None, f"Audio com {dur:.0f}s: o limite do teste e {MAX_SEGUNDOS}s. Corte um trecho e envie de novo."

    # Transcricao automatica da mix: audio -> MIDI polifonico (Basic Pitch)
    from basic_pitch.inference import predict

    _, midi_data, _ = predict(path, _modelo_basic_pitch())
    tmp = tempfile.mkdtemp(prefix="musicanalyzer-")
    midi_path = os.path.join(tmp, "transcricao.mid")
    midi_data.write(midi_path)

    mel = ler_melodia(midi_path)
    if not mel:
        return None, "A transcricao nao encontrou notas nesse trecho. Tente um trecho com melodia mais clara."
    grade = grade_acordes(midi_path)
    tab = gerar_tablatura(mel)
    sc = montar_arranjo(mel, grade)
    out = os.path.join(tmp, "arranjo.musicxml")
    sc.write("musicxml", out)

    texto_tab = "\n".join(
        f"beat {e['inicio']:.0f}: {e['nome']} - corda {e['corda']}, casa {e['casa']} ({e['ritmo']})"
        for e in tab
        if e["corda"]
    )
    resumo = (
        f"{len(mel)} notas transcritas da mix | grade de acordes: "
        f"{', '.join(g['acorde'] or '-' for g in grade)}\n\n{texto_tab}"
    )
    return out, resumo


demo = gr.Interface(
    fn=processar,
    inputs=gr.File(
        label="Sua musica (audio)",
        file_types=["audio"],
    ),
    outputs=[
        gr.File(label="Partitura do arranjo (MusicXML)"),
        gr.Textbox(label="Tablatura de violao com ritmo", lines=12),
    ],
    title="MusicAnalyzer - envie sua musica, receba o arranjo",
    description=(
        f"Teste gratuito com limites declarados: audio de ate {MAX_SEGUNDOS}s e "
        f"{MAX_MB} MB, fila publica (1 processamento por vez). A transcricao e "
        "automatica a partir da mix (Basic Pitch), sem separacao de stems neste "
        "tier - a melodia e a nota mais aguda de cada instante e a grade de "
        "acordes e uma heuristica por compasso."
    ),
)

if __name__ == "__main__":
    demo.queue(max_size=20, default_concurrency_limit=1).launch()
