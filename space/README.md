---
title: MusicAnalyzer — envie sua música, receba o arranjo
emoji: 🎼
colorFrom: indigo
colorTo: purple
sdk: gradio
app_file: app.py
pinned: false
---

# MusicAnalyzer — teste ao vivo

Envie **a sua música** (áudio de até 90 segundos e 15 MB) e receba o
**arranjo**: a partitura em MusicXML e a **tablatura de violão com ritmo**.

Como funciona: o áudio é transcrito automaticamente pelo **Basic Pitch**
(Spotify) direto da mix — neste tier gratuito **não há separação de
stems** (limite declarado): a melodia é a nota mais aguda de cada
instante e a grade de acordes é uma heurística por compasso, geradas
pelo módulo `arranjo` do projeto
[MusicAnalyzer](https://github.com/MacielG/MusicAnalyzer).

Controle de volume: fila pública com 1 processamento por vez (máx. 20
na fila). Letra **nunca** é inventada: sem fonte/transcrição, o trecho
fica marcado como pendente — neste teste a letra não é exibida.
