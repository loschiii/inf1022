# -*- coding: utf-8 -*-
"""
semantica.py - Validacoes semanticas da linguagem ObsAct

Algumas regras descritas no enunciado NAO podem ser expressas diretamente
em uma gramatica livre de contexto LALR(1) (ou poderiam, mas a custo de uma
explosao de tokens lexicos / estados do parser). Por isso, sao verificadas
nesta etapa separada, DEPOIS que a arvore sintatica (AST) ja foi construida
com sucesso pelo parser.

Essa separacao (sintaxe vs. semantica) e' uma pratica padrao em
compiladores reais e facilita a explicacao do projeto na arguicao: o
parser garante que o programa "tem a forma certa"; a analise semantica
garante que ele "faz sentido" dado o dominio da linguagem.

Regras verificadas aqui (todas citadas no enunciado, secao 1.1):
  1. namedevice so' pode conter letras (nao digitos, nao "_").
  2. namedevice e' obrigatorio (nao pode ser vazio) -- garantido pelo lexer,
     que so' reconhece IDs com pelo menos 1 caractere.
  3. msg e namedevice tem no maximo 100 caracteres (msg ja' e' truncada e
     avisada pelo lexer; aqui revalidamos namedevice).
  4. Todo dispositivo usado em um comando (ligar/desligar/verificar/alerta)
     deve ter sido declarado antes na secao de DEVICES.
  5. Variaveis numericas (observation) sao sempre inteiras e nao-negativas
     (verificado nos literais NUM, que o lexer ja' so' aceita como
     sequencia de digitos, portanto sempre >= 0).
"""


class ErroSemantico(Exception):
    """Erro de semantica: a sintaxe esta correta, mas o programa viola
    alguma regra da linguagem ObsAct (ex.: dispositivo nao declarado)."""


def _nome_eh_apenas_letras(nome):
    return nome.isalpha()


def _coletar_namedevices_usados(cmds):
    """Percorre os comandos e devolve a lista de (namedevice, contexto)
    usados em acoes, para checagem de declaracao previa."""
    usados = []

    def visita_var(var):
        # 'act_execute' usado como valor (ex.: verificar(d)) tambem conta
        if var[0] == 'act_execute':
            usados.append((var[2], 'verificar(...)'))

    def visita_obs(obs):
        if obs[0] == 'cmp':
            visita_var(obs[1])
            visita_var(obs[3])
        elif obs[0] == 'and':
            visita_obs(obs[1])
            visita_obs(obs[2])

    def visita_cmd(cmd):
        tipo = cmd[0]
        if tipo == 'attrib':
            visita_var(cmd[2])
        elif tipo == 'act_execute':
            usados.append((cmd[2], cmd[1]))
        elif tipo == 'act_alert':
            usados.append((cmd[1], 'enviar alerta'))
        elif tipo == 'act_broadcast':
            for nd in cmd[1]:
                usados.append((nd, 'enviar alerta para todos'))
        elif tipo == 'if':
            visita_obs(cmd[1])
            for sub in cmd[2]:
                visita_cmd(sub)
            if cmd[3]:
                for sub in cmd[3]:
                    visita_cmd(sub)

    for cmd in cmds:
        visita_cmd(cmd)
    return usados


def validar(ast):
    """
    Executa todas as validacoes semanticas sobre a AST de um programa
    ObsAct. Lanca ErroSemantico com uma mensagem clara na primeira
    violacao encontrada. Nao retorna nada em caso de sucesso.
    """
    _, devices, cmds = ast

    nomes_declarados = set()
    for (_, namedevice, observation) in devices:
        # Regra 1: namedevice so' pode conter letras.
        if not _nome_eh_apenas_letras(namedevice):
            raise ErroSemantico(
                f"O nome de dispositivo '{namedevice}' e invalido: "
                f"namedevice so pode conter letras (regra da secao 1.1 do enunciado)."
            )
        # Regra 3 (parte do namedevice): limite de 100 caracteres.
        if len(namedevice) > 100:
            raise ErroSemantico(
                f"O nome de dispositivo '{namedevice}' excede 100 caracteres."
            )
        nomes_declarados.add(namedevice)

    # Regra 4: todo namedevice usado em um comando precisa ter sido
    # declarado antes na secao de dispositivos.
    for namedevice, contexto in _coletar_namedevices_usados(cmds):
        if namedevice not in nomes_declarados:
            raise ErroSemantico(
                f"O dispositivo '{namedevice}' foi usado em '{contexto}' mas "
                f"nunca foi declarado com 'dispositivo : {{...}}'."
            )
