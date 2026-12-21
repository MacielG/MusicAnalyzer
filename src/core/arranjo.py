"""Arranjo completo a partir do que o MusicAnalyzer ja produz (stems -> MIDI).

Entregavel (padrao do projeto): a PARTITURA do arranjo - melodia do vocal com
tempo e duracoes, grade de acordes com tempo, e a TABLATURA de violao com
ritmo - exportavel em MusicXML. Diagrama de acorde e peca menor dentro disso.

LETRA - rota honesta, sem excecao: a letra so entra por transcricao do stem
vocal (Whisper, com timestamps) alinhada as notas por `alinhar_letra`. Nota
sem palavra alinhada e marcada como sem letra (instrumental/pendente).
NENHUMA letra e inventada por este modulo.

Limites declarados: o simbolo de acorde por compasso e heuristica (raiz pela
nota mais grave/frequente do compasso; qualidade maior/menor pela terca);
a posicao na tablatura e escolha algoritmica simples (menor casa, continuidade
com a nota anterior), nao a digitacao que um musico escolheria em todo caso.
"""
from music21 import converter, stream, note, harmony, meter, tempo as m21tempo

AFINACAO_VIOLAO = [('E', 40), ('A', 45), ('D', 50), ('G', 55), ('B', 59), ('e', 64)]  # corda 6->1, MIDI da corda solta

def ler_melodia(midi_path):
    """Le o MIDI (stem vocal transcrito) e devolve as notas com tempo."""
    s = converter.parse(midi_path).flatten()
    notas = []
    for n in s.recurse().notes:
        if n.isNote:
            notas.append({'nome': n.nameWithOctave, 'midi': n.pitch.midi,
                          'inicio': float(n.offset), 'duracao': float(n.duration.quarterLength)})
        elif n.isChord:
            p = max(n.pitches, key=lambda p: p.midi)
            notas.append({'nome': p.nameWithOctave, 'midi': p.midi,
                          'inicio': float(n.offset), 'duracao': float(n.duration.quarterLength)})
    return sorted(notas, key=lambda x: x['inicio'])

def _simbolo_acorde(pitch_classes, graves):
    if not pitch_classes: return None
    raiz = graves[0] % 12 if graves else min(pitch_classes)
    nomes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    terca_maior = (raiz + 4) % 12 in pitch_classes
    terca_menor = (raiz + 3) % 12 in pitch_classes
    quinta = (raiz + 7) % 12 in pitch_classes
    if terca_menor and not terca_maior: suf = 'm'
    elif terca_maior: suf = ''
    elif quinta: suf = '5'
    else: suf = ''
    return nomes[raiz] + suf

def grade_acordes(midi_path, beats_por_compasso=4):
    """Grade de acordes com tempo: um simbolo por compasso, do MIDI de acompanhamento."""
    s = converter.parse(midi_path).flatten()
    por_compasso = {}
    for n in s.recurse().notes:
        compasso = int(float(n.offset) // beats_por_compasso)
        pcs, graves = por_compasso.setdefault(compasso, (set(), []))
        for p in (n.pitches if n.isChord else [n.pitch]):
            pcs.add(p.midi % 12); graves.append(p.midi)
    grade = []
    for c in sorted(por_compasso):
        pcs, graves = por_compasso[c]
        grade.append({'compasso': c + 1, 'inicio_beat': c * beats_por_compasso,
                      'acorde': _simbolo_acorde(pcs, sorted(graves))})
    return grade

def alinhar_letra(notas, segmentos):
    """Alinha a transcricao do stem vocal (segmentos com inicio/fim em beats e
    palavras) as notas por tempo. Retorna (notas_com_letra, pendentes).
    Segmento vazio/ausente => tudo pendente: letra nunca e inventada."""
    palavras = []
    for seg in (segmentos or []):
        for i, w in enumerate(seg.get('palavras', [])):
            palavras.append(w)
    saida, pendentes = [], 0
    usadas = set()
    for n in notas:
        cand = [i for i, w in enumerate(palavras)
                if i not in usadas and w['inicio'] <= n['inicio'] < w['fim']]
        letra = None
        if cand:
            letra = palavras[cand[0]]['texto']; usadas.add(cand[0])
        else:
            pendentes += 1
        saida.append({**n, 'letra': letra})
    return saida, pendentes

_SIMBOLO_RITMO = [(4.0, 'w'), (3.0, 'h.'), (2.0, 'h'), (1.5, 'q.'), (1.0, 'q'), (0.5, 'e'), (0.25, 's')]

def _ritmo(dur):
    for v, s in _SIMBOLO_RITMO:
        if abs(dur - v) < 0.06: return s
    return 'q' if dur >= 0.75 else 'e'

def gerar_tablatura(notas):
    """Tablatura de violao COM ritmo: para cada nota, corda/casa escolhidas
    (menor casa; desempate pela continuidade com a posicao anterior) e a
    duracao em simbolo ritmico (w/h/q/e/s) alinhada a coluna da nota."""
    eventos = []; anterior = None
    for n in notas:
        melhor = None
        for ci, (nome_corda, base) in enumerate(AFINACAO_VIOLAO):
            casa = n['midi'] - base
            if 0 <= casa <= 15:
                custo = casa + (abs(casa - anterior) * 0.3 if anterior is not None else 0)
                if melhor is None or custo < melhor[0]: melhor = (custo, 6 - ci, casa)
        if melhor is None:
            eventos.append({**n, 'corda': None, 'casa': None, 'ritmo': _ritmo(n['duracao']), 'fora_do_braco': True})
        else:
            _, corda, casa = melhor; anterior = casa
            eventos.append({**n, 'corda': corda, 'casa': casa, 'ritmo': _ritmo(n['duracao']), 'fora_do_braco': False})
    return eventos

def montar_arranjo(melodia, grade, bpm=100, formula='4/4'):
    """Monta a partitura (music21): parte da melodia com os acordes da grade
    marcados no tempo. Exportavel em MusicXML por quem chama."""
    from music21 import metadata as _md
    sc = stream.Score()
    sc.metadata = _md.Metadata(title='Arranjo - MusicAnalyzer', composer='MusicAnalyzer (arranjo automatico)')
    sc.insert(0, m21tempo.MetronomeMark(number=bpm))
    parte = stream.Part()
    parte.partName = 'Melodia'
    parte.partAbbreviation = 'Mel.'
    parte.insert(0, meter.TimeSignature(formula))
    for g in grade:
        cs = harmony.ChordSymbol(g['acorde']) if g['acorde'] else note.Rest(quarterLength=0)
        if g['acorde']: parte.insert(g['inicio_beat'], cs)
    for n in melodia:
        nn = note.Note(n['nome'], quarterLength=max(n['duracao'], 0.25))
        if n.get('letra'): nn.lyric = n['letra']
        parte.insert(n['inicio'], nn)
    sc.insert(0, parte)
    return sc


# ---------- LETRA: fontes reais, nunca invencao ----------
import re as _re

def analisar_lrc(texto_lrc, bpm=100):
    """Converte letra sincronizada (formato LRC) em segmentos com palavras e
    tempos em BEATS (via BPM). A duracao de cada linha vai ate a proxima;
    as palavras dividem a linha em partes iguais - aproximacao DECLARADA."""
    linhas = []
    for m in _re.finditer(r'\[(\d+):(\d+(?:\.\d+)?)\]\s*(.*)', texto_lrc or ''):
        t = int(m.group(1)) * 60 + float(m.group(2))
        linhas.append((t, m.group(3).strip()))
    linhas = [(t, txt) for t, txt in linhas if txt]
    segs = []
    for i, (t, txt) in enumerate(linhas):
        fim = linhas[i + 1][0] if i + 1 < len(linhas) else t + 4 * 60 / bpm
        palavras_txt = txt.split()
        passo = (fim - t) / max(len(palavras_txt), 1)
        palavras = [{'texto': w, 'inicio': (t + j * passo) * bpm / 60, 'fim': (t + (j + 1) * passo) * bpm / 60}
                    for j, w in enumerate(palavras_txt)]
        segs.append({'inicio_beat': t * bpm / 60, 'palavras': palavras})
    return segs

def buscar_letra_lrclib(artista, titulo, duracao_s=None, http_get=None):
    """Busca letra na LRCLIB (base aberta, sem chave). Devolve os segmentos
    sincronizados ou None (sem letra encontrada -> trecho fica pendente)."""
    import json as _json, urllib.request as _u, urllib.parse as _up
    params = {'artist_name': artista, 'track_name': titulo}
    if duracao_s: params['duration'] = int(duracao_s)
    url = 'https://lrclib.net/api/get?' + _up.urlencode(params)
    try:
        if http_get is not None:
            dados = http_get(url)
        else:
            req = _u.Request(url, headers={'User-Agent': 'MusicAnalyzer (github.com/MacielG/MusicAnalyzer)'})
            with _u.urlopen(req, timeout=15) as r: dados = _json.loads(r.read().decode())
    except Exception:
        return None
    if not dados or dados.get('instrumental'): return None
    sinc = dados.get('syncedLyrics')
    return {'fonte': 'LRCLIB', 'sincronizada': bool(sinc), 'lrc': sinc, 'texto': dados.get('plainLyrics')}

def transcrever_groq(audio_path, bpm=100, api_key=None, http_post=None):
    """Transcreve o stem vocal via Whisper na Groq (whisper-large-v3) e devolve
    segmentos com palavras em beats. A chave e de quem executa (variavel
    GROQ_API_KEY do ambiente de execucao); sem chave ou sem resposta, devolve
    None - e a letra fica pendente, nunca inventada."""
    import os as _os, json as _json
    chave = api_key or _os.environ.get('GROQ_API_KEY')
    if not chave and http_post is None: return None
    if http_post is not None:
        dados = http_post(audio_path, chave)
    else:
        import urllib.request as _u
        # multipart simples via requests quando disponivel no ambiente do usuario
        try:
            import requests
            with open(audio_path, 'rb') as f:
                r = requests.post('https://api.groq.com/openai/v1/audio/transcriptions',
                                  headers={'Authorization': f'Bearer {chave}'},
                                  files={'file': f}, data={'model': 'whisper-large-v3', 'response_format': 'verbose_json',
                                                           'timestamp_granularities[]': 'word'}, timeout=120)
            dados = r.json()
        except Exception:
            return None
    palavras = []
    for w in (dados or {}).get('words', []):
        palavras.append({'texto': w['word'].strip(), 'inicio': float(w['start']) * bpm / 60, 'fim': float(w['end']) * bpm / 60})
    return {'fonte': 'Groq Whisper (whisper-large-v3)', 'segmentos': [{'palavras': palavras}] if palavras else []}
