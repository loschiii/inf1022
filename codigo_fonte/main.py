# -*- coding: utf-8 -*-
"""
main.py - Programa principal do compilador ObsAct -> Python

Uso:
    python3 main.py exemplos/ex1.obsact

Le' um arquivo .obsact, executa a analise lexica e sintatica (lexer.py +
parser.py), gera o codigo Python equivalente (codegen.py) e salva o
resultado em um arquivo .py com o mesmo nome base, na mesma pasta.

Para executar o programa gerado, basta rodar o .py resultante a partir do
diretorio raiz do projeto (onde esta' obsact_runtime.py):

    python3 exemplos/ex1.py
"""

import sys
import os

from lexer import lexer
from parser import parser
from codegen import gerar_codigo
from semantica import validar, ErroSemantico


def compilar(caminho_entrada):
    """Compila um unico arquivo .obsact e devolve o caminho do .py gerado."""
    with open(caminho_entrada, encoding='utf-8') as f:
        codigo_fonte = f.read()

    # zera o contador de linha do lexer entre arquivos, para mensagens de
    # erro corretas quando varios arquivos sao compilados na mesma execucao
    lexer.lineno = 1

    ast = parser.parse(codigo_fonte, lexer=lexer)

    # analise semantica: a sintaxe pode estar correta, mas o programa
    # ainda pode violar regras da linguagem (ver semantica.py)
    validar(ast)

    codigo_python = gerar_codigo(ast)

    caminho_saida = os.path.splitext(caminho_entrada)[0] + '.py'
    with open(caminho_saida, 'w', encoding='utf-8') as f:
        f.write(codigo_python)

    return caminho_saida


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Uso: python3 main.py <arquivo.obsact> [arquivo2.obsact ...]')
        sys.exit(1)

    for caminho in sys.argv[1:]:
        try:
            saida = compilar(caminho)
            print(f'OK: {caminho} -> {saida}')
        except SyntaxError as e:
            print(f'ERRO SINTATICO ao compilar {caminho}: {e}')
            sys.exit(1)
        except ErroSemantico as e:
            print(f'ERRO SEMANTICO ao compilar {caminho}: {e}')
            sys.exit(1)
