# -*- coding: utf-8 -*-
"""
obsact_runtime.py - Funcoes de runtime exigidas pelo enunciado (secao 1.3)

Todo programa traduzido a partir de ObsAct importa este modulo e usa estas
5 funcoes sempre que uma acao de ligar/desligar/verificar/alerta e' executada
para um dispositivo. Isso evita gerar 5 funcoes repetidas em CADA arquivo
.py de saida -- o codigo gerado apenas faz "from obsact_runtime import *"
e chama as funcoes.

As funcoes abaixo seguem fielmente o pseudocodigo do enunciado (secao 1.3),
adaptado para Python:

    function ligar(namedevice)       -> imprime "<namedevice> ligado!" e retorna 1
    function desligar(namedevice)    -> imprime "<namedevice> desligado!" e retorna 0
    function verificar(namedevice)   -> imprime o estado atual e retorna 1 ou 0
    function alerta(namedevice, msg) -> imprime o alerta enviado a um dispositivo
    function alerta(namedevice, msg, var) -> idem, concatenando msg + " " + var

Como Python nao tem sobrecarga de funcoes por numero de parametros (nao da'
para ter duas funcoes "alerta" diferentes so' pela assinatura, como no
pseudocodigo em C/Java do enunciado), implementamos uma UNICA funcao
`alerta(namedevice, msg, var=None)` que cobre os dois casos -- documentado
no relatorio como uma adaptacao necessaria da linguagem de destino.

Estado dos dispositivos
------------------------
Para que `verificar` tenha um comportamento determinístico e util nos
testes (em vez de simplesmente "depende do estado que ele esta'", como diz
o pseudocodigo do enunciado), mantemos um dicionario `_estado_dispositivos`
que comeca com todo dispositivo DESLIGADO (0) e e' atualizado sempre que
`ligar`/`desligar` sao chamados. Isso e' uma extensao nossa, documentada no
relatorio, que torna os programas de teste reprodutiveis.
"""

# Guarda o estado (1 = ligado, 0 = desligado) de cada dispositivo já manipulado.
_estado_dispositivos = {}


def ligar(namedevice):
    """Liga um dispositivo. Retorna 1, como especificado no enunciado."""
    _estado_dispositivos[namedevice] = 1
    print(f"{namedevice} ligado!")
    return 1


def desligar(namedevice):
    """Desliga um dispositivo. Retorna 0, como especificado no enunciado."""
    _estado_dispositivos[namedevice] = 0
    print(f"{namedevice} desligado!")
    return 0


def verificar(namedevice):
    """
    Verifica o estado atual de um dispositivo.

    Dispositivos nunca ligados/desligados antes sao considerados
    DESLIGADOS por padrao (extensao documentada no relatorio, pois o
    enunciado nao especifica um estado inicial).
    """
    estado = _estado_dispositivos.get(namedevice, 0)
    if estado == 1:
        print(f"{namedevice} esta ligado.")
    else:
        print(f"{namedevice} esta desligado.")
    return estado


def alerta(namedevice, msg, var=None):
    """
    Envia um alerta para um dispositivo.

    - alerta(namedevice, msg)       -> imprime apenas a mensagem.
    - alerta(namedevice, msg, var)  -> concatena msg + " " + var, conforme
      especificado na secao 1.1 do enunciado (ex.: "Temperatura medida esta
      em 37").
    """
    print(f"{namedevice} recebeu o alerta:")
    if var is not None:
        print(f"{msg} {var}")
    else:
        print(msg)
