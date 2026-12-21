from src.core.arranjo import alinhar_letra, gerar_tablatura, _simbolo_acorde

def test_alinhar_letra_sem_transcricao_tudo_pendente():
    notas = [{'nome': 'C4', 'midi': 60, 'inicio': 0.0, 'duracao': 1.0}]
    saida, pend = alinhar_letra(notas, [])
    assert saida[0]['letra'] is None and pend == 1  # letra nunca inventada

def test_alinhar_letra_por_tempo():
    notas = [{'nome': 'C4', 'midi': 60, 'inicio': 0.0, 'duracao': 1.0},
             {'nome': 'D4', 'midi': 62, 'inicio': 1.0, 'duracao': 1.0}]
    segs = [{'palavras': [{'texto': 'sol', 'inicio': 0.0, 'fim': 1.0}]}]
    saida, pend = alinhar_letra(notas, segs)
    assert saida[0]['letra'] == 'sol' and saida[1]['letra'] is None and pend == 1

def test_tablatura_com_ritmo():
    ev = gerar_tablatura([{'nome': 'E4', 'midi': 64, 'inicio': 0.0, 'duracao': 1.0},
                          {'nome': 'C4', 'midi': 60, 'inicio': 1.0, 'duracao': 0.5}])
    assert ev[0]['corda'] == 1 and ev[0]['casa'] == 0 and ev[0]['ritmo'] == 'q'
    assert ev[1]['ritmo'] == 'e' and not ev[1]['fora_do_braco']

def test_simbolo_acorde():
    assert _simbolo_acorde({0, 4, 7}, [48]) == 'C'
    assert _simbolo_acorde({9, 0, 4}, [45]) == 'Am'
