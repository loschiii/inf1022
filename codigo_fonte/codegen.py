# -*- coding: utf-8 -*-
"""
codegen.py - Gerador de codigo Python a partir da AST de ObsAct

Recebe a AST produzida por parser.py (formato documentado no topo de
parser.py) e gera um arquivo .py equivalente, que importa as 5 funcoes
obrigatorias de obsact_runtime.py (ligar, desligar, verificar, alerta) e
reproduz, em Python puro, a logica do programa ObsAct original.

Estrategia geral
-----------------
1. Toda OBSERVATION (variavel de sensor) usada no programa se torna uma
   variavel Python normal, inicializada com 0 (regra da secao 1.4 do
   enunciado: "todo valor de observation que nao for definido pelo
   programador... deve ser definido para zero").
2. Cada comando da AST e' traduzido recursivamente para uma ou mais linhas
   de codigo Python, respeitando a indentacao de blocos "if/else".
3. Os literais de dispositivo (namedevice) sao passados como strings para
   as funcoes do runtime.
"""


INDENT = "    "


# ---------------------------------------------------------------------------
# Helpers para extrair nomes de observation usados no programa, para que
# todos eles possam ser pre-inicializados com 0 (secao 1.4 do enunciado)
# antes de qualquer comando ser executado.
# ---------------------------------------------------------------------------


def _coletar_obsids_de_var(var, out):
    tipo = var[0]
    if tipo == 'obsid':
        out.add(var[1])
    elif tipo == 'act_execute':
        # ('act_execute', acao, namedevice) usado como valor (ex.: verificar(x))
        # nao introduz uma observation nova, nada a fazer aqui.
        pass
    # 'num' e 'bool' sao literais, nao introduzem observation.


def _coletar_obsids_de_obs(obs, out):
    if obs[0] == 'cmp':
        _coletar_obsids_de_var(obs[1], out)
        _coletar_obsids_de_var(obs[3], out)
    elif obs[0] == 'and':
        _coletar_obsids_de_obs(obs[1], out)
        _coletar_obsids_de_obs(obs[2], out)


def _coletar_obsids_de_cmd(cmd, out):
    tipo = cmd[0]
    if tipo == 'attrib':
        out.add(cmd[1])
        _coletar_obsids_de_var(cmd[2], out)
    elif tipo == 'if':
        _coletar_obsids_de_obs(cmd[1], out)
        for sub in cmd[2]:
            _coletar_obsids_de_cmd(sub, out)
        if cmd[3]:
            for sub in cmd[3]:
                _coletar_obsids_de_cmd(sub, out)
    elif tipo == 'act_alert':
        if cmd[3]:
            out.add(cmd[3])
    elif tipo == 'act_broadcast':
        if cmd[3]:
            out.add(cmd[3])
    # 'act_execute' (ligar/desligar/verificar) nao introduz observation.


def coletar_todas_observations(devices, cmds):
    """
    Retorna o conjunto de todos os nomes de observation usados no programa:
    tanto os declarados em "dispositivo : {nome, observation}" quanto os
    que aparecem soltos em comandos (set, se, alertas).
    """
    out = set()
    for dev in devices:
        if dev[2] is not None:
            out.add(dev[2])
    for cmd in cmds:
        _coletar_obsids_de_cmd(cmd, out)
    return out


# ---------------------------------------------------------------------------
# Geracao de expressoes (valores e condicoes)
# ---------------------------------------------------------------------------


def gerar_valor(var):
    """Traduz um VAR (lado direito de atribuicao ou lado de comparacao) para
    uma expressao Python (string)."""
    tipo = var[0]
    if tipo == 'num':
        return str(var[1])
    if tipo == 'bool':
        return 'True' if var[1] else 'False'
    if tipo == 'obsid':
        return var[1]
    if tipo == 'act_execute':
        _, acao, namedevice = var
        return f'{acao}({namedevice!r})'
    raise ValueError(f"Valor (VAR) desconhecido na AST: {var}")


def gerar_obs(obs):
    """Traduz uma OBS (condicao do 'se') para uma expressao booleana Python."""
    tipo = obs[0]
    if tipo == 'cmp':
        _, esquerda, op, direita = obs
        op_python = '==' if op == '==' else ('!=' if op == '!=' else op)
        return f'({gerar_valor(esquerda)} {op_python} {gerar_valor(direita)})'
    if tipo == 'and':
        return f'({gerar_obs(obs[1])} and {gerar_obs(obs[2])})'
    raise ValueError(f"Condicao (OBS) desconhecida na AST: {obs}")


# ---------------------------------------------------------------------------
# Geracao de comandos (statements)
# ---------------------------------------------------------------------------


def gerar_cmd(cmd, nivel):
    """
    Traduz um unico comando da AST para uma lista de linhas de codigo Python
    (cada linha ja' indentada de acordo com `nivel`).
    """
    pad = INDENT * nivel
    tipo = cmd[0]

    if tipo == 'attrib':
        _, obsid, valor = cmd
        return [f'{pad}{obsid} = {gerar_valor(valor)}']

    if tipo == 'act_execute':
        _, acao, namedevice = cmd
        return [f'{pad}{acao}({namedevice!r})']

    if tipo == 'act_alert':
        _, namedevice, msg, obs_opcional = cmd
        if obs_opcional:
            return [f'{pad}alerta({namedevice!r}, {msg!r}, {obs_opcional})']
        return [f'{pad}alerta({namedevice!r}, {msg!r})']

    if tipo == 'act_broadcast':
        _, lista_devices, msg, obs_opcional = cmd
        linhas = []
        for namedevice in lista_devices:
            if obs_opcional:
                linhas.append(f'{pad}alerta({namedevice!r}, {msg!r}, {obs_opcional})')
            else:
                linhas.append(f'{pad}alerta({namedevice!r}, {msg!r})')
        return linhas

    if tipo == 'if':
        _, obs, cmds_then, cmds_else = cmd
        linhas = [f'{pad}if {gerar_obs(obs)}:']
        linhas += gerar_bloco(cmds_then, nivel + 1)
        if cmds_else:
            linhas.append(f'{pad}else:')
            linhas += gerar_bloco(cmds_else, nivel + 1)
        return linhas

    raise ValueError(f"Comando desconhecido na AST: {cmd}")


def gerar_bloco(cmds, nivel):
    """Traduz uma lista de comandos. Garante que blocos nunca fiquem vazios
    (Python exige ao menos um 'pass' dentro de if/else)."""
    linhas = []
    for cmd in cmds:
        linhas += gerar_cmd(cmd, nivel)
    if not linhas:
        linhas = [f'{INDENT * nivel}pass']
    return linhas


# ---------------------------------------------------------------------------
# Geracao do programa completo
# ---------------------------------------------------------------------------


def gerar_codigo(ast, nome_modulo_runtime='obsact_runtime'):
    """
    Recebe a AST inteira do programa (('program', devices, cmds)) e devolve
    uma string com o codigo .py completo, pronto para ser executado.
    """
    _, devices, cmds = ast

    linhas = []
    linhas.append('# -*- coding: utf-8 -*-')
    linhas.append('"""')
    linhas.append('Codigo Python gerado automaticamente a partir de um programa ObsAct.')
    linhas.append('Gerado por codegen.py -- NAO EDITAR MANUALMENTE.')
    linhas.append('"""')
    # Garante que obsact_runtime.py seja encontrado independente de onde
    # o arquivo gerado for executado (a pasta do runtime e' sempre o pai
    # da pasta onde o .py gerado esta', pois main.py salva o .py ao lado
    # do .obsact, dentro de exemplos/, e o runtime fica em codigo_fonte/).
    linhas.append('import sys as _sys, os as _os')
    linhas.append('_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))')
    linhas.append(f'from {nome_modulo_runtime} import ligar, desligar, verificar, alerta')
    linhas.append('')

    # Inicializacao de todas as observations com 0, conforme secao 1.4 do
    # enunciado, ANTES de aplicar os "set" explicitos do programa (que vem
    # depois e sobrescrevem o valor default quando presentes).
    observations = sorted(coletar_todas_observations(devices, cmds))
    linhas.append('# --- Inicializacao das observations (sensores) com valor 0 ---')
    linhas.append('# Regra do enunciado (secao 1.4): toda observation nao definida')
    linhas.append('# explicitamente pelo programador comeca valendo 0.')
    if observations:
        for nome in observations:
            linhas.append(f'{nome} = 0')
    else:
        linhas.append('# (nenhuma observation foi declarada neste programa)')
    linhas.append('')

    linhas.append('# --- Comandos do programa ObsAct ---')
    if cmds:
        linhas += gerar_bloco(cmds, 0)
    else:
        linhas.append('pass')
    linhas.append('')

    return '\n'.join(linhas)
