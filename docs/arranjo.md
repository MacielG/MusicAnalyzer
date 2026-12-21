# Arranjo completo — desenho e estado (20/12/2026)

**O entregável do MusicAnalyzer é o ARRANJO COMPLETO**, não diagramas soltos: partitura com a melodia do vocal (tempo, tom, notas e durações), a grade de acordes com tempo, e a tablatura de violão com ritmo — pro músico pegar, ler e tocar. Diagrama de acorde é peça menor dentro disso.

## O que foi construído nesta rodada (`src/core/arranjo.py`)
- `ler_melodia(midi)` — notas do stem vocal transcrito (MIDI do Basic Pitch) com início e duração em tempos.
- `grade_acordes(midi)` — um símbolo de acorde por compasso a partir do MIDI de acompanhamento, com o tempo de cada compasso. Heurística declarada: raiz pela nota mais grave do compasso; qualidade (maior/menor/5) pelas terças/quinta presentes.
- `gerar_tablatura(notas)` — tablatura de violão **com ritmo**: corda/casa por nota (menor casa, continuidade com a anterior) e símbolo de duração (w/h/q/e/s) por evento.
- `montar_arranjo(...)` — partitura em music21 (melodia + acordes no tempo + andamento/fórmula) exportável em **MusicXML** (formato padrão de notação, abre em MuseScore/Finale/Dorico).
- `alinhar_letra(notas, segmentos)` — **a única rota da letra**: transcrição do stem vocal (Whisper, com timestamps) alinhada às notas por tempo.

## Letra — regra inviolável
Letra **nunca** é inventada. Sem transcrição, ou onde ela não alcança, a nota fica marcada **sem letra (instrumental/pendente)**. No exemplo de prova abaixo, as 15 notas ficaram pendentes — é o comportamento correto, não uma falha escondida.

## Prova (exemplo de ponta a ponta, 20/12/2026)
Os MIDIs em `output/` do repo são ponteiros Git LFS (sem áudio/MIDI real utilizável neste ambiente), então a prova usa um **exemplo sintético declarado**: frase original de 4 compassos gerada em MIDI (melodia + acompanhamento C–Am–F–G). O pipeline do arranjo rodou sobre ele: 15 notas lidas, grade recuperada **C – Am – F – G** (1 símbolo por compasso, nos tempos certos), tablatura com 15 eventos (0 fora do braço), MusicXML exportado, testes do módulo **4/4**. A folha do arranjo (pauta + grade + tablatura) gerada dessa execução está na página do projeto no portfólio.

## Limites nomeados (com a rota de cada um)
1. **Música real de ponta a ponta** — pendente de um áudio real processável (stems + MIDIs reais; os do repo são LFS). Rota: rodar o pipeline existente (Spleeter/Basic Pitch) sobre um áudio e alimentar o arranjo com os MIDIs resultantes.
2. **Letra cantada** — a função de alinhamento existe e é testada; falta acoplar o Whisper sobre o stem vocal real (mesma pendência do item 1).
3. **PDF da partitura** — o MusicXML sai; PDF exige gravador externo (MuseScore/LilyPond), ausente neste ambiente. Rota: abrir o MusicXML no MuseScore.
4. **Símbolo de acorde por compasso** é heurística simples (não captura inversões, extensões nem acordes de passagem) e a **digitação da tablatura** é escolha algorítmica, não a de um músico — declarados no código.
