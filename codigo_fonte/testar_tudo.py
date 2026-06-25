# -*- coding: utf-8 -*-
"""
testar_tudo.py - Script de teste automatizado do compilador ObsAct

Executa, em sequencia, os 3 tipos de teste descritos no relatorio:

  1. Testes POSITIVOS (pasta exemplos/): cada .obsact deve ser compilado
     com sucesso para .py, e o .py resultante deve executar sem lancar
     nenhuma excecao.

  2. Testes NEGATIVOS (pasta exemplos_invalidos/): cada .obsact deve
     FALHAR na compilacao (erro lexico, sintatico ou semantico), pois
     contem uma violacao proposital da linguagem. Se algum desses
     arquivos compilar com sucesso, isso indica um problema no
     analisador (ele deveria ter rejeitado o programa).

  3. Resumo final com contagem de sucessos/falhas de cada categoria.

Uso:
    python3 testar_tudo.py
"""

import glob
import os
import subprocess
import sys

from lexer import lexer
from parser import parser
from codegen import gerar_codigo
from semantica import validar, ErroSemantico

RAIZ = os.path.dirname(os.path.abspath(__file__))


def compilar_para_string(caminho_obsact):
    """Compila um .obsact e devolve o codigo Python gerado (sem salvar em
    disco). Lanca SyntaxError ou ErroSemantico em caso de problema."""
    with open(caminho_obsact, encoding='utf-8') as f:
        fonte = f.read()
    lexer.lineno = 1
    ast = parser.parse(fonte, lexer=lexer)
    validar(ast)
    return gerar_codigo(ast)


def testar_positivos():
    print("\n" + "=" * 70)
    print("TESTES POSITIVOS (exemplos/ -- devem compilar E executar com sucesso)")
    print("=" * 70)

    arquivos = sorted(
        glob.glob(os.path.join(RAIZ, 'exemplos', '*.obsact')),
        key=lambda p: (len(os.path.basename(p)), os.path.basename(p))
    )

    sucesso, falha = 0, 0
    for caminho in arquivos:
        nome = os.path.basename(caminho)
        try:
            codigo_py = compilar_para_string(caminho)
        except (SyntaxError, ErroSemantico) as e:
            print(f"  [FALHA] {nome}: erro na compilacao -> {e}")
            falha += 1
            continue

        caminho_py_tmp = caminho.replace('.obsact', '_gerado_tmp.py')
        with open(caminho_py_tmp, 'w', encoding='utf-8') as f:
            f.write(codigo_py)

        resultado = subprocess.run(
            [sys.executable, caminho_py_tmp],
            cwd=RAIZ, capture_output=True, text=True,
            env={**os.environ, 'PYTHONPATH': RAIZ}
        )
        os.remove(caminho_py_tmp)

        if resultado.returncode != 0:
            print(f"  [FALHA] {nome}: erro ao EXECUTAR o codigo gerado:")
            print(f"          {resultado.stderr.strip().splitlines()[-1] if resultado.stderr else '(sem stderr)'}")
            falha += 1
        else:
            saida = resultado.stdout.strip().replace('\n', ' | ') or '(sem saida)'
            print(f"  [ OK  ] {nome}: {saida}")
            sucesso += 1

    print(f"\n  -> {sucesso} sucesso(s), {falha} falha(s) em {len(arquivos)} teste(s) positivo(s).")
    return sucesso, falha


def testar_negativos():
    print("\n" + "=" * 70)
    print("TESTES NEGATIVOS (exemplos_invalidos/ -- devem FALHAR na compilacao)")
    print("=" * 70)

    arquivos = sorted(glob.glob(os.path.join(RAIZ, 'exemplos_invalidos', '*.obsact')))

    sucesso, falha = 0, 0
    for caminho in arquivos:
        nome = os.path.basename(caminho)
        try:
            compilar_para_string(caminho)
            print(f"  [FALHA] {nome}: deveria ter sido REJEITADO, mas compilou normalmente!")
            falha += 1
        except (SyntaxError, ErroSemantico) as e:
            tipo = "sintatico/lexico" if isinstance(e, SyntaxError) else "semantico"
            print(f"  [ OK  ] {nome}: rejeitado corretamente ({tipo}) -> {e}")
            sucesso += 1

    print(f"\n  -> {sucesso} rejeicao(oes) corretas, {falha} falha(s) em {len(arquivos)} teste(s) negativo(s).")
    return sucesso, falha


if __name__ == '__main__':
    pos_ok, pos_fail = testar_positivos()
    neg_ok, neg_fail = testar_negativos()

    print("\n" + "=" * 70)
    print("RESUMO GERAL")
    print("=" * 70)
    print(f"  Testes positivos: {pos_ok} OK / {pos_fail} FALHA")
    print(f"  Testes negativos: {neg_ok} OK / {neg_fail} FALHA")
    total_falhas = pos_fail + neg_fail
    if total_falhas == 0:
        print("\n  TODOS OS TESTES PASSARAM.")
        sys.exit(0)
    else:
        print(f"\n  {total_falhas} TESTE(S) FALHARAM.")
        sys.exit(1)
