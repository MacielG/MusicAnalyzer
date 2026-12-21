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
    sc = stream.Score()
    sc.insert(0, m21tempo.MetronomeMark(number=bpm))
    parte = stream.Part()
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
