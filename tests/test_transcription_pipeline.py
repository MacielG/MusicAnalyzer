"""
Tests focados na transcrição (MIDI) e etapas cruciais do pipeline.
- test_transcribe_notes_smoke: smoke test que exige um arquivo de voz existente (procura por alguns caminhos comuns gerados pelo pipeline). Pula se não encontrar.
- test_transcribe_notes_invalid: garante que uma entrada inválida falhe de forma controlada.
- test_full_transcription_chunked: teste pesado (chunking + spleeter + transcrição). Marcado com @pytest.mark.slow e pulado por padrão; ative export RUN_SLOW_TESTS=1 para rodar.

Esses testes foram escritos para serem resistentes e fáceis de rodar localmente.
"""

import os
import pytest
from src.core.audio_processor import transcribe_notes, separate_stems


def _find_vocals_candidate():
    candidates = [
        os.path.join('output_test', 'Marina Sena - Ouro de Tolo (Clipe Oficial)', 'vocals.wav'),
        os.path.join('output', 'chunk_test_10', 'stems', 'Marina Sena - Ouro de Tolo (Clipe Oficial)', 'vocals_eco.wav'),
        'input/test.mp3',
    ]
    for p in candidates:
        """
        Tests focados na transcrição (MIDI) e etapas cruciais do pipeline.

        - test_transcribe_notes_smoke: smoke test que exige um arquivo de voz existente (procura por alguns caminhos comuns gerados pelo pipeline). Pula se não encontrar.
        - test_transcribe_notes_invalid: garante que uma entrada inválida falhe de forma controlada.
        - test_full_transcription_chunked: teste pesado (chunking + spleeter + transcrição). Marcado com @pytest.mark.slow e pulado por padrão; ative export RUN_SLOW_TESTS=1 para rodar.

        Estes testes foram escritos para serem resistentes e fáceis de rodar localmente.
        """

        import os
        import pytest
        from src.core.audio_processor import transcribe_notes, separate_stems


        def _find_vocals_candidate():
            candidates = [
                os.path.join('output_test', 'Marina Sena - Ouro de Tolo (Clipe Oficial)', 'vocals.wav'),
                os.path.join('output', 'chunk_test_10', 'stems', 'Marina Sena - Ouro de Tolo (Clipe Oficial)', 'vocals_eco.wav'),
                'input/test.mp3',
            ]
            for p in candidates:
                if os.path.exists(p):
                    return p
            return None


        def test_transcribe_notes_smoke(tmp_path):
            """Smoke test: transcreve um arquivo de voz já disponível e verifica saída MIDI."""
            vocals = _find_vocals_candidate()
            if vocals is None:
                pytest.skip("Nenhum arquivo de voz de amostra encontrado; gere stems com spleeter ou coloque um arquivo em 'input/'")
            midi_dir = str(tmp_path / 'midi')
            os.makedirs(midi_dir, exist_ok=True)

            result = transcribe_notes(vocals, midi_dir)
            assert isinstance(result, list), 'transcribe_notes deve retornar lista de caminhos de arquivos MIDI'
            assert len(result) > 0
            for f in result:
                assert os.path.exists(f), f'Arquivo MIDI esperado não encontrado: {f}'


        def test_transcribe_notes_invalid():
            """Entrada inválida deve falhar de forma controlada."""
            bad = 'input/invalid.mp3'
            if not os.path.exists(bad):
                pytest.skip("Arquivo invalid.mp3 ausente")
            with pytest.raises(Exception):
                transcribe_notes(bad, 'output/invalid_midi')


        @pytest.mark.slow
        def test_full_transcription_chunked(tmp_path):
            """Teste completo (pesado): chunking + spleeter + transcrição. Ative definindo RUN_SLOW_TESTS=1 no ambiente."""
            if os.environ.get('RUN_SLOW_TESTS') != '1':
                pytest.skip("Teste pesado: export RUN_SLOW_TESTS=1 para ativar")

            mp3 = 'input/Marina Sena - Ouro de Tolo (Clipe Oficial).mp3'
            if not os.path.exists(mp3):
                pytest.skip('Arquivo de entrada ausente')

            stems_dir = str(tmp_path / 'stems')
            midi_dir = str(tmp_path / 'midi')
            os.makedirs(stems_dir, exist_ok=True)
            os.makedirs(midi_dir, exist_ok=True)

            stems = separate_stems(mp3, stems_dir)
            assert len(stems) >= 2
            vocals_path = [s for s in stems if 'vocals' in s or 'vocals_eco' in s][0]

            mids = transcribe_notes(vocals_path, midi_dir)
            assert isinstance(mids, list)
            assert len(mids) > 0
            for m in mids:
                assert os.path.exists(m)
