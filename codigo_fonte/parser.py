# -*- coding: utf-8 -*-
"""
parser.py - Analisador Sintatico da linguagem ObsAct

Implementado com PLY (Python Lex-Yacc), que constroi um analisador
ascendente no estilo LALR(1), conforme solicitado no enunciado.

O parser consome os tokens produzidos por lexer.py e produz uma Arvore
Sintatica Abstrata (AST), representada por tuplas Python, que sera
consumida pelo gerador de codigo (codegen.py).

------------------------------------------------------------------
Formato da AST (documentado tambem no relatorio)
------------------------------------------------------------------
Programa:
    ('program', devices, cmds)

devices: lista de
    ('device', namedevice, observation_ou_None)

cmds: lista de comandos, cada um podendo ser:
    ('attrib', obsid, valor)                       -> set obsid = VALOR
    ('if', obs, cmds_then, cmds_else_ou_None)       -> se OBS entao ... [senao ...]
    ('act_execute', acao, namedevice)               -> ligar/desligar/verificar X
    ('act_alert', namedevice, msg, obs_ou_None)     -> enviar alerta
    ('act_broadcast', lista_devices, msg, obs_ou_None) -> enviar alerta para todos

valor (lado direito de um ATTRIB):
    ('num', n) | ('bool', b) | ('obsid', nome) | ('act_execute', acao, namedevice)

obs (condicao de um SE), pode ser composta por '&&':
    ('cmp', esquerda, oplogic, direita)
    ('and', obs, obs)

esquerda/direita de uma comparacao (VAR da gramatica original, estendido):
    ('num', n) | ('bool', b) | ('obsid', nome)
"""

import ply.yacc as yacc
from lexer import tokens  # noqa: F401  (PLY exige que 'tokens' esteja visivel)

# ---------------------------------------------------------------------------
# PROGRAM -> DEVICES CMDS
# ---------------------------------------------------------------------------


def p_program(p):
    'program : devices cmds'
    p[0] = ('program', p[1], p[2])


# ---------------------------------------------------------------------------
# DEVICES -> DEVICE DEVICES | DEVICE
# ---------------------------------------------------------------------------


def p_devices_many(p):
    'devices : device devices'
    p[0] = [p[1]] + p[2]


def p_devices_one(p):
    'devices : device'
    p[0] = [p[1]]


# DEVICE -> dispositivo : { namedevice } | dispositivo : { namedevice , observation }
# Extensao: aceitamos tambem "dispositivo { ... }" (sem o ':'), pois aparece
# assim em alguns exemplos do proprio enunciado (secao 1.2/1.3). Isso e
# documentado no relatorio como tolerancia sintatica.

def p_device_simple(p):
    'device : DISPOSITIVO COLON LBRACE ID RBRACE'
    p[0] = ('device', p[4], None)


def p_device_simple_no_colon(p):
    'device : DISPOSITIVO LBRACE ID RBRACE'
    p[0] = ('device', p[3], None)


def p_device_with_obs(p):
    'device : DISPOSITIVO COLON LBRACE ID COMMA ID RBRACE'
    p[0] = ('device', p[4], p[6])


def p_device_with_obs_no_colon(p):
    'device : DISPOSITIVO LBRACE ID COMMA ID RBRACE'
    p[0] = ('device', p[3], p[5])


# ---------------------------------------------------------------------------
# CMDS -> CMD . CMDS | CMD .
#
# Particularidade importante da nossa gramatica: um OBSACT (comando "se")
# JA TERMINA SOZINHO -- o "." que aparece em "se OBS entao ACAO." e' o MESMO
# "." exigido pela regra CMDS para fechar aquele comando (no enunciado nao
# existem dois pontos finais para um unico "se ... entao ...", apenas um).
# Por isso, "cmds" trata os comandos em duas categorias:
#   - attrib/act:  exigem um "." DEPOIS deles (ex.: "set x = 1." , "ligar Y.")
#   - obsact:      JA contem seu proprio terminador (um "." interno, no caso
#                  do ramo de 1 comando, ou um "}" no caso do ramo em bloco),
#                  entao NAO se espera nenhum "." extra depois de um obsact.
# Essa distincao evita duplicar a contagem do "." e elimina a ambiguidade
# LALR(1) entre o "." que fecha o comando interno do "se" e o "." que
# fecharia o "se" como um todo (o enunciado usa um unico "." para os dois
# papeis simultaneamente).
# ---------------------------------------------------------------------------


def p_cmds_many_terminated(p):
    'cmds : termcmd DOT cmds'
    p[0] = [p[1]] + p[3]


def p_cmds_one_terminated(p):
    'cmds : termcmd DOT'
    p[0] = [p[1]]


def p_cmds_many_obsact(p):
    'cmds : obsact cmds'
    p[0] = [p[1]] + p[2]


def p_cmds_one_obsact(p):
    'cmds : obsact'
    p[0] = [p[1]]


# termcmd: comandos que precisam de um "." explicito depois deles.
def p_termcmd_attrib(p):
    'termcmd : attrib'
    p[0] = p[1]


def p_termcmd_act(p):
    'termcmd : act'
    p[0] = p[1]


# Nota: o conceito "CMD -> ATTRIB | OBSACT | ACT" da gramatica do enunciado
# esta' representado aqui por "termcmd" (ATTRIB | ACT, que exigem um "."
# explicito depois) e por "obsact" tratado separadamente em "cmds" (pois
# ja se autotermina). Nao existe um nao-terminal "cmd" solto porque, dentro
# do corpo de um "se" sem chaves, so fazem sentido ATTRIB/ACT (um "se"
# dentro de outro "se" sem nenhum delimitador seria ambiguo para o parser
# decidir onde termina cada um); para aninhar um "se" dentro de outro,
# basta usar a forma com chaves: "se OBS entao { se OBS2 entao ACAO. }".



# ---------------------------------------------------------------------------
# ATTRIB -> set observation = VAR | set observation = ACTEXECUTE
# ---------------------------------------------------------------------------


def p_attrib_var(p):
    'attrib : SET ID EQUALS var'
    p[0] = ('attrib', p[2], p[4])


def p_attrib_actexecute(p):
    'attrib : SET ID EQUALS actexecute'
    p[0] = ('attrib', p[2], p[4])


# ---------------------------------------------------------------------------
# OBSACT -> se OBS entao CMDS | se OBS entao CMDS senao CMDS
#
# Problema pratico: a gramatica original nao usa nenhum delimitador explicito
# de fim de bloco -- ela apenas empilha "CMD ." um apos o outro (ver exemplo
# da secao 1.2 do enunciado, em que varios "CMD." aparecem indentados sob um
# "se", sem nenhuma marca de fechamento). Isso e' inerentemente AMBIGUO para
# qualquer parser LALR(1): ao ver "CMD .", o parser nao tem como decidir, com
# apenas 1 token de lookahead, se aquele "." fecha o bloco do "se" ou se e'
# apenas mais um comando dentro dele -- nos dois casos a pilha e o proximo
# token sao identicos.
#
# Solucao adotada (e documentada no relatorio como alteracao na gramatica,
# permitida pelo enunciado na secao 1.5): quando o corpo do "se"/"senao" tem
# UM UNICO comando, ele e' escrito exatamente como no enunciado, sem
# delimitador: "se OBS entao CMD."  Quando o corpo tem MAIS DE UM comando,
# ele deve ser delimitado por chaves: "se OBS entao { CMD. CMD. }". As 6
# combinacoes (com/sem senao, cada ramo com/sem chaves) sao escritas como
# producoes diretas de "obsact" -- evitamos introduzir um nao-terminal
# "block" intermediario porque, em LALR(1), um nao-terminal extra cujas
# producoes "imitam" outro (aqui, imitando "cmds") faz o gerador criar
# estados que parecem iguais na pilha mas tem follow-sets diferentes; isso
# fazia o parser perder a acao de reducao correta exatamente quando o "se"
# era o ULTIMO comando do arquivo (o lookahead "$end" nao estava previsto
# no estado do nao-terminal duplicado). Escrever as producoes diretamente
# elimina essa duplicacao e resolve o problema sem ambiguidade nenhuma.
# ---------------------------------------------------------------------------


def p_obsact_simple(p):
    'obsact : SE obs ENTAO termcmd DOT'
    p[0] = ('if', p[2], [p[4]], None)


def p_obsact_simple_block(p):
    'obsact : SE obs ENTAO LBRACE cmds RBRACE'
    p[0] = ('if', p[2], p[5], None)


def p_obsact_else(p):
    'obsact : SE obs ENTAO termcmd SENAO termcmd DOT'
    p[0] = ('if', p[2], [p[4]], [p[6]])


def p_obsact_else_block_block(p):
    'obsact : SE obs ENTAO LBRACE cmds RBRACE SENAO LBRACE cmds RBRACE'
    p[0] = ('if', p[2], p[5], p[9])


def p_obsact_else_block_simple(p):
    'obsact : SE obs ENTAO LBRACE cmds RBRACE SENAO termcmd DOT'
    p[0] = ('if', p[2], p[5], [p[8]])


def p_obsact_else_simple_block(p):
    'obsact : SE obs ENTAO termcmd SENAO LBRACE cmds RBRACE'
    p[0] = ('if', p[2], [p[4]], p[7])




# ---------------------------------------------------------------------------
# OBS -> observation OPLOGIC VAR | observation OPLOGIC VAR && OBS
# ---------------------------------------------------------------------------


def p_obs_simple(p):
    'obs : var OPLOGIC var'
    p[0] = ('cmp', p[1], p[2], p[3])


def p_obs_and(p):
    'obs : var OPLOGIC var AND obs'
    p[0] = ('and', ('cmp', p[1], p[2], p[3]), p[5])


# ---------------------------------------------------------------------------
# VAR -> num | bool | observation
#
# A gramatica original define VAR como "num | bool". Estendemos VAR para
# tambem aceitar um ID (nome de uma observacao), pois isso e necessario
# para os proprios exemplos do enunciado funcionarem -- por exemplo:
#     se movimento == True entao ligar lampada.
#     se estado_ventilador == 0 entao ligar ventilador.
# em que o LADO ESQUERDO da comparacao tambem e' uma observation (variavel),
# nao apenas um literal. Essa alteracao e documentada no relatorio.
# ---------------------------------------------------------------------------


def p_var_num(p):
    'var : NUM'
    p[0] = ('num', p[1])


def p_var_true(p):
    'var : TRUE'
    p[0] = ('bool', True)


def p_var_false(p):
    'var : FALSE'
    p[0] = ('bool', False)


def p_var_obsid(p):
    'var : ID'
    p[0] = ('obsid', p[1])


# Extensao: permite usar "verificar(namedevice)" diretamente dentro de uma
# comparacao OBS, sem precisar de um "set" intermediario antes. Exemplo
# (presente nos exemplos do enunciado, ligeiramente adaptado):
#     se verificar(umidificador) == 0 entao ligar umidificador.
# Sem esta extensao, o programador seria obrigado a sempre fazer
# "set x = verificar(d)." antes de qualquer "se" que dependa do estado
# atual de um dispositivo, o que a secao 1.2 do enunciado nao exige.
def p_var_verificar(p):
    'var : VERIFICAR LPAREN ID RPAREN'
    p[0] = ('act_execute', 'verificar', p[3])


# ---------------------------------------------------------------------------
# ACT -> ACTEXECUTE | ACTALERT
# ---------------------------------------------------------------------------


def p_act_execute(p):
    'act : actexecute'
    p[0] = p[1]


def p_act_alert(p):
    'act : actalert'
    p[0] = p[1]


# ACTEXECUTE -> ACTION namedevice   (ligar X | desligar X | verificar X)
def p_actexecute(p):
    'actexecute : action ID'
    p[0] = ('act_execute', p[1], p[2])


def p_action_ligar(p):
    'action : LIGAR'
    p[0] = 'ligar'


def p_action_desligar(p):
    'action : DESLIGAR'
    p[0] = 'desligar'


def p_action_verificar(p):
    'action : VERIFICAR'
    p[0] = 'verificar'


# Observacao: a forma "verificar(namedevice)" usada como VALOR (lado direito
# de um "set") e' tratada por meio de "var : VERIFICAR LPAREN ID RPAREN"
# (ver secao de VAR acima), que produz a mesma tupla ('act_execute',
# 'verificar', namedevice). Nao duplicamos essa regra aqui em "actexecute"
# para nao gerar um conflito reduce/reduce no parser.


# ---------------------------------------------------------------------------
# ACTALERT -> enviar alerta (msg) namedevice
#           | enviar alerta (msg, observation) namedevice
#
# Extensoes (documentadas no relatorio):
#   1) Forma sem parenteses, presente nos exemplos do enunciado:
#        enviar alerta "msg" namedevice.
#   2) Broadcast (obrigatorio pelo enunciado, secao 1.1):
#        enviar alerta (msg) para todos : nd1, nd2, ... .
#      e a variante com observacao:
#        enviar alerta (msg, observation) para todos : nd1, nd2 .
# ---------------------------------------------------------------------------


def p_actalert_simple(p):
    'actalert : ENVIAR ALERTA LPAREN MSG RPAREN ID'
    p[0] = ('act_alert', p[6], p[4], None)


def p_actalert_with_obs(p):
    'actalert : ENVIAR ALERTA LPAREN MSG COMMA ID RPAREN ID'
    p[0] = ('act_alert', p[8], p[4], p[6])


def p_actalert_no_paren(p):
    'actalert : ENVIAR ALERTA MSG ID'
    p[0] = ('act_alert', p[4], p[3], None)


def p_actalert_no_paren_with_obs(p):
    'actalert : ENVIAR ALERTA MSG COMMA ID ID'
    p[0] = ('act_alert', p[6], p[3], p[5])


def p_actalert_broadcast(p):
    'actalert : ENVIAR ALERTA LPAREN MSG RPAREN PARA TODOS COLON devicelist'
    p[0] = ('act_broadcast', p[9], p[4], None)


def p_actalert_broadcast_with_obs(p):
    'actalert : ENVIAR ALERTA LPAREN MSG COMMA ID RPAREN PARA TODOS COLON devicelist'
    p[0] = ('act_broadcast', p[11], p[4], p[6])


# devicelist -> namedevice , devicelist | namedevice
def p_devicelist_many(p):
    'devicelist : ID COMMA devicelist'
    p[0] = [p[1]] + p[3]


def p_devicelist_one(p):
    'devicelist : ID'
    p[0] = [p[1]]


# ---------------------------------------------------------------------------
# Tratamento de erro sintatico
# ---------------------------------------------------------------------------


def p_error(p):
    if p:
        raise SyntaxError(f"Erro sintatico na linha {p.lineno}: token inesperado '{p.value}' (tipo {p.type})")
    else:
        raise SyntaxError("Erro sintatico: fim de arquivo inesperado (faltou um '.' ou um '}' ?)")


parser = yacc.yacc()


# ---------------------------------------------------------------------------
# Execucao direta: roda o parser sobre todos os exemplos da pasta exemplos/
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    import glob
    import os
    import pprint

    arquivos = sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'exemplos', '*.obsact')))

    sucesso, falha = 0, 0
    for caminho in arquivos:
        nome = os.path.basename(caminho)
        print(f"\n{'=' * 60}\nTestando parser em: {nome}\n{'=' * 60}")
        with open(caminho, encoding='utf-8') as f:
            dados = f.read()
        try:
            ast = parser.parse(dados)
            print("OK - AST gerada com sucesso:")
            pprint.pprint(ast)
            sucesso += 1
        except SyntaxError as e:
            print(f"FALHA: {e}")
            falha += 1

    print(f"\nResumo: {sucesso} sucesso(s), {falha} falha(s) em {len(arquivos)} exemplo(s).")
