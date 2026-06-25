# -*- coding: utf-8 -*-
"""
lexer.py - Analisador Lexico da linguagem ObsAct

Implementado com PLY (Python Lex-Yacc).

Responsavel por transformar o texto-fonte (.obsact) em uma sequencia de
tokens que sera consumida pelo analisador sintatico (parser.py).
"""

import ply.lex as lex

# ---------------------------------------------------------------------------
# Palavras reservadas da linguagem
# ---------------------------------------------------------------------------
# Obs: comparamos em minusculas no t_ID, entao aqui as chaves ficam em
# minusculas. Isso deixa a linguagem case-insensitive para palavras-chave
# (ex.: "Se" e "se" sao equivalentes), o que facilita a vida de quem escreve
# os programas de teste.
reserved = {
    'dispositivo': 'DISPOSITIVO',
    'set':         'SET',
    'se':          'SE',
    'entao':       'ENTAO',
    'senao':       'SENAO',
    'ligar':       'LIGAR',
    'desligar':    'DESLIGAR',
    'verificar':   'VERIFICAR',
    'enviar':      'ENVIAR',
    'alerta':      'ALERTA',
    'para':        'PARA',
    'todos':       'TODOS',
    'true':        'TRUE',
    'false':       'FALSE',
}

# ---------------------------------------------------------------------------
# Lista completa de tokens (terminais) reconhecidos pelo lexer
# ---------------------------------------------------------------------------
tokens = [
    'NUM',          # numero inteiro nao-negativo
    'MSG',          # string entre aspas duplas (mensagem de alerta)
    'ID',           # identificador generico: pode ser namedevice OU observation
                    # (a gramatica original usa "namedevice" formado so' por
                    # letras tanto em maiusculas quanto minusculas -- ver
                    # exemplos do enunciado: "Termometro", mas tambem
                    # "ventilador", "lampada", "umidificador" -- por isso a
                    # distincao NAO pode ser feita no lexer por capitalizacao.
                    # Quem decide se um ID e' um namedevice ou uma observation
                    # e' o PARSER, pela posicao em que o token aparece na
                    # gramatica (ex.: logo apos "dispositivo :" ou "ligar" =>
                    # namedevice; logo apos "set" ou dentro de uma OBS antes
                    # do operador relacional => observation).
    'OPLOGIC',      # operador relacional: > < >= <= == !=
    'AND',          # operador logico "&&"
    'EQUALS',       # operador de atribuicao "="
    'COLON',        # ":"
    'COMMA',        # ","
    'DOT',          # "."  (fim de ATTRIB / OBSACT)
    'LBRACE',       # "{"
    'RBRACE',       # "}"
    'LPAREN',       # "("
    'RPAREN',       # ")"
] + list(reserved.values())

# ---------------------------------------------------------------------------
# Tokens simples (expressoes regulares diretas)
# ---------------------------------------------------------------------------
t_COLON   = r':'
t_COMMA   = r','
t_DOT     = r'\.'
t_LBRACE  = r'\{'
t_RBRACE  = r'\}'
t_LPAREN  = r'\('
t_RPAREN  = r'\)'
t_AND     = r'&&'

# ---------------------------------------------------------------------------
# Tokens que precisam de funcao (ordem de definicao = prioridade de match
# quando os comprimentos das regras coincidem; com funcoes, PLY ordena pelo
# tamanho da regex, entao colocamos operadores de 2 caracteres antes dos de 1)
# ---------------------------------------------------------------------------


def t_OPLOGIC(t):
    r'==|!=|>=|<=|>|<'
    return t


def t_EQUALS(t):
    r'='
    return t


def t_MSG(t):
    r'"[^"\n]*"'
    # remove as aspas e valida o limite de 100 caracteres exigido pelo enunciado
    t.value = t.value[1:-1]
    if len(t.value) > 100:
        print(f"Aviso lexico (linha {t.lineno}): mensagem com mais de 100 caracteres "
              f"sera truncada -> '{t.value[:100]}'")
        t.value = t.value[:100]
    return t


def t_NUM(t):
    r'\d+'
    t.value = int(t.value)
    return t


def t_ID(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    lowered = t.value.lower()

    # 1) palavra reservada?
    if lowered in reserved:
        t.type = reserved[lowered]
        return t

    # 2) identificador generico. A gramatica original permite namedevice
    #    tanto em maiuscula ("Termometro", "Monitor") quanto em minuscula
    #    ("ventilador", "lampada", "umidificador") -- logo a capitalizacao
    #    NAO e' um criterio lexico confiavel para diferenciar namedevice de
    #    observation. Essa distincao e' resolvida pelo PARSER, de acordo
    #    com a posicao sintatica em que o identificador aparece.
    t.type = 'ID'
    return t


# ---------------------------------------------------------------------------
# Caracteres ignorados, comentarios, contagem de linha e erros
# ---------------------------------------------------------------------------
t_ignore = ' \t\r'


def t_COMMENT(t):
    r'\#.*'
    # comentarios de linha iniciados por "#" -- extensao nossa, nao
    # presente no enunciado original, documentada no relatorio.
    pass


def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)


def t_error(t):
    print(f"Erro lexico na linha {t.lineno}: caractere inesperado '{t.value[0]}'")
    t.lexer.skip(1)


lexer = lex.lex()


# ---------------------------------------------------------------------------
# Execucao direta: roda o lexer sobre todos os exemplos da pasta exemplos/
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    import glob
    import os

    arquivos = sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'exemplos', '*.obsact')))

    for caminho in arquivos:
        nome = os.path.basename(caminho)
        print(f"\n{'=' * 60}\nTestando lexer em: {nome}\n{'=' * 60}")
        with open(caminho, encoding='utf-8') as f:
            dados = f.read()
        lexer.input(dados)
        total = 0
        while True:
            tok = lexer.token()
            if not tok:
                break
            total += 1
            print(tok)
        print(f"-> {total} tokens reconhecidos.")
