"""Nomes de pessoas usados nos documentos gerados.
Ficam em config_local.json na raiz do projeto, que NÃO vai para o Git (dados pessoais).
Sem esse arquivo, os textos saem com termos genéricos. Modelo: config_local.exemplo.json."""
import json, os
_P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config_local.json')
_D = {'sindico_jan_mai': 'Síndico do período', 'sindico_atual': 'Síndico atual', 'emitente_nf_recusada_038': 'pessoa física (CPF)'}
NOMES = dict(_D, **(json.load(open(_P, encoding='utf-8')) if os.path.exists(_P) else {}))
