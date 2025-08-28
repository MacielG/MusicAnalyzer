import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

try:
    from music21 import harmony, chord as m21_chord, note as m21_note, interval as m21_interval
except Exception:
    harmony = None
    m21_chord = None
    m21_note = None
    m21_interval = None


class ChordFormsGenerator:
    def __init__(self):
        # Formas comuns predefinidas por instrumento (fallbacks rápidos)
        self.common_forms = {
            "guitar": {
                "C": ["x32010", "8-10-10-9-8-8", "x35553"],
                "G": ["320003", "355433"],
                "D": ["xx0232", "x57775"],
            },
            "piano": {
                "C": ["C4-E4-G4", "C3-G3-E4-C5"],
                "G": ["G3-B3-D4", "G2-D3-G3-B3"],
                "D": ["D4-F#4-A4", "D3-A3-D4-F#4"],
            },
            "ukulele": {
                "C": ["0003", "5433"],
                "G": ["0232", "4232"],
                "D": ["2220", "xx20"],
            }
        }

    def generate_chord_forms(self, chord_symbol: str, instrument: str = "guitar") -> List[str]:
        """Retorna formas de acorde para um instrumento específico.

        Se existir no dicionário, retorna; caso contrário tenta gerar dinamicamente
        usando music21.harmony.ChordSymbol quando disponível.
        """
        if instrument in self.common_forms and chord_symbol in self.common_forms[instrument]:
            return self.common_forms[instrument][chord_symbol]

        return self._generate_dynamic_forms(chord_symbol, instrument)

    def _generate_dynamic_forms(self, chord_symbol: str, instrument: str) -> List[str]:
        """Gera formas de acorde dinamicamente a partir de um símbolo de acorde.

        Observação: implementação simplificada — devolve formas básicas. Para uma
        geração completa, implementar algoritmo de voice-leading com restrições por instrumento.
        """
        # Se music21 disponível, usar harmony.ChordSymbol para interpretar
        try:
            if harmony is not None:
                # sanitize input: if chord_symbol looks like a stringified tuple or contains
                # characters that music21 can't parse (eg. parentheses from stringified tuples),
                # try to extract the chord token
                import re

                cs_input = chord_symbol
                if isinstance(cs_input, str):
                    # remove surrounding tuple-like wrappers
                    if cs_input.startswith('(') and cs_input.endswith(')'):
                        # try to extract the inner quoted part
                        try:
                            import ast

                            t = ast.literal_eval(cs_input)
                            if isinstance(t, (list, tuple)) and len(t) > 1:
                                cs_input = t[1]
                        except Exception:
                            # fall back to regex extraction
                            m = re.search(r"[A-G][#b]?[a-zA-Z0-9_\+\-]*(?:\/[A-G][#b]?[0-9]*)?", cs_input)
                            if m:
                                cs_input = m.group(0)

                    # final strip
                    cs_input = cs_input.strip()

                cs = harmony.ChordSymbol(cs_input)
                # extrair notas do símbolo (pode incluir omit/alter etc.)
                try:
                    pitches = [p.nameWithOctave for p in cs.pitches]
                except Exception:
                    pitches = []

                if instrument == "guitar":
                    if pitches:
                        generated = ["-".join(pitches)]
                        generated.append("Forma dinâmica gerada")
                        return generated
                    # indicar indisponibilidade clara para o caller/UI
                    return ["forma-indisponivel"]

                if instrument == "piano":
                    if pitches:
                        return ["-".join(pitches)]
                    return [cs.figure if hasattr(cs, 'figure') else cs_input]

                if instrument == "ukulele":
                    if pitches:
                        return ["-".join(pitches)]
                    return ["0003"]

            # Sem music21, retornar placeholder limpo
            # attempt to extract a chord token
            import re
            if isinstance(chord_symbol, str):
                m = re.search(r"[A-G][#b]?[a-zA-Z0-9_\+\-]*(?:\/[A-G][#b]?[0-9]*)?", chord_symbol)
                if m:
                    return [f"auto:{m.group(0)}"]
            return [f"auto:{chord_symbol}"]
        except Exception as e:
            logger.exception("Erro na geração dinâmica de formas para %s: %s", chord_symbol, e)
            return ["forma-indisponivel"]

    def generate_chord_diagram(self, chord_form: str, instrument: str) -> str:
        if instrument == "guitar":
            return self._generate_guitar_diagram(chord_form)
        if instrument == "ukulele":
            return self._generate_ukulele_diagram(chord_form)
        return chord_form

    def _generate_ukulele_diagram(self, chord_form: str) -> str:
        # espera formato de 4 caracteres (ex: '0003') ou 'x' marcadores
        s = chord_form.strip()
        if len(s) < 4:
            s = s.rjust(4, '0')
        lines = [f"A | {s[3]} |", f"E | {s[2]} |", f"C | {s[1]} |", f"G | {s[0]} |"]
        return "\n".join(lines)

    def _generate_guitar_diagram(self, chord_form: str) -> str:
        """Gera diagrama simples de violão a partir de uma forma como 'x32010' ou '320003'.

        A ordenação interna considera a primeira casa como corda mais grave (E baixo) e
        a saída textual tem a corda 'e' (mi agudo) como primeira linha por convenção visual.
        """
        s = chord_form.strip()
        # Remover espaços
        s = s.replace(' ', '')
        # Aceitar tanto 'x32010' quanto '320010' (6 caracteres sem o 'x')
        if s.startswith('x') and len(s) >= 7:
            s2 = s[1:7]
        else:
            s2 = s[-6:]

        # Preencher com '-' para indicar corda não tocada
        if len(s2) < 6:
            s2 = s2.rjust(6, '-')

        # strings em ordem low->high: E A D G B E
        low_to_high = list(s2)
        # para diagrama visual queremos high->low (e, B, G, D, A, E)
        high_to_low = list(reversed(low_to_high))

        names = ['e', 'B', 'G', 'D', 'A', 'E']
        lines = []
        for name, char in zip(names, high_to_low):
            lines.append(f"{name} | {char} |")
        return "\n".join(lines)