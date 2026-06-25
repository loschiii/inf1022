# Trabalho Final INF1022 — Compilador ObsAct

**Aluno:** Pedro Loschi Giovannini
**Matrícula:** 2421257
**Disciplina:** INF1022 — Compiladores
**Professor:** Vitor Pinheiro e Edward Hermann

---

## 1. Descrição do Trabalho

Foi desenvolvido um **transpilador** (compilador fonte-a-fonte) para a linguagem **ObsAct**, uma linguagem de automação de sensores e dispositivos IoT. O compilador recebe como entrada um programa `.obsact` e produz como saída um programa equivalente em **Python 3**.

A implementação utiliza **PLY (Python Lex-Yacc)**, que gera analisadores ascendentes no método **LALR(1)**, conforme exigido pelo enunciado.

---

## 2. Estrutura de Arquivos

```
inf1022/
├── README.md                        ← este relatório
└── codigo_fonte/
    ├── main.py                      ← orquestrador principal
    ├── lexer.py                     ← analisador léxico (PLY lex)
    ├── parser.py                    ← analisador sintático LALR(1) (PLY yacc)
    ├── semantica.py                 ← verificações semânticas
    ├── codegen.py                   ← gerador de código Python
    ├── obsact_runtime.py            ← funções de runtime exigidas pelo enunciado
    ├── testar_tudo.py               ← script de teste automatizado
    ├── exemplos/
    │   ├── ex1.obsact  …  ex20.obsact   ← 20 casos de teste válidos
    └── exemplos_invalidos/
        ├── erro1_falta_ponto.obsact
        ├── erro2_device_nao_declarado.obsact
        ├── erro3_namedevice_com_numero.obsact
        ├── erro4_token_invalido.obsact
        └── erro5_chave_nao_fechada.obsact
```

---

## 3. Como Executar

### Pré-requisito

```bash
pip3 install ply
```

### Compilar um arquivo ObsAct

```bash
cd codigo_fonte
python3 main.py exemplos/ex1.obsact
```

Gera `exemplos/ex1.py`. Para executar o código gerado:

```bash
python3 exemplos/ex1.py
```

### Compilar múltiplos arquivos de uma vez

```bash
python3 main.py exemplos/ex1.obsact exemplos/ex2.obsact
```

### Rodar todos os testes automaticamente

```bash
cd codigo_fonte
python3 testar_tudo.py
```

O script compila e executa os 20 exemplos válidos, e verifica se os 5 exemplos inválidos são corretamente rejeitados. A saída esperada é:

```
Testes positivos: 20 OK / 0 FALHA
Testes negativos:  5 OK / 0 FALHA
TODOS OS TESTES PASSARAM.
```

---

## 4. Arquitetura do Compilador

O compilador é dividido em quatro etapas sequenciais:

```
arquivo.obsact
      │
      ▼
  [lexer.py]        Análise Léxica   → sequência de tokens
      │
      ▼
  [parser.py]       Análise Sintática → AST (árvore sintática abstrata)
      │
      ▼
  [semantica.py]    Análise Semântica → validação de regras contextuais
      │
      ▼
  [codegen.py]      Geração de Código → arquivo .py
```

### 4.1 Analisador Léxico (`lexer.py`)

Implementado com `ply.lex`. Reconhece os seguintes tokens:

| Categoria | Exemplos |
|---|---|
| Palavras reservadas | `dispositivo`, `set`, `se`, `entao`, `senao`, `ligar`, `desligar`, `verificar`, `enviar`, `alerta`, `para`, `todos`, `True`, `False` |
| Identificador (`ID`) | `ventilador`, `temperatura`, `Monitor` |
| Número (`NUM`) | `0`, `40`, `100` |
| Mensagem (`MSG`) | `"Temperatura alta"` |
| Operador relacional (`OPLOGIC`) | `>`, `<`, `>=`, `<=`, `==`, `!=` |
| Símbolos | `:` `,` `.` `{` `}` `(` `)` `=` `&&` |

As palavras reservadas são reconhecidas de forma **case-insensitive** (`SE`, `Se` e `se` são equivalentes). Mensagens com mais de 100 caracteres são truncadas com aviso, conforme a seção 1.3 do enunciado.

### 4.2 Analisador Sintático (`parser.py`)

Implementado com `ply.yacc`, que gera uma tabela LALR(1) automaticamente a partir das regras de produção. Produz uma **AST** representada por tuplas Python aninhadas.

### 4.3 Analisador Semântico (`semantica.py`)

Percorre a AST e verifica regras que não podem ser expressas na gramática livre de contexto:

- `namedevice` só pode conter letras (sem dígitos nem `_`)
- `namedevice` e `msg` têm no máximo 100 caracteres
- Todo dispositivo usado em um comando deve ter sido declarado na seção de `dispositivo`
- Variáveis numéricas são inteiras e não-negativas (garantido pelo lexer)

### 4.4 Gerador de Código (`codegen.py`)

Percorre a AST e gera um arquivo `.py` completo que:

1. Ajusta o `sys.path` para encontrar `obsact_runtime.py` independentemente de onde for executado
2. Importa as funções de runtime (`ligar`, `desligar`, `verificar`, `alerta`)
3. Inicializa todas as `observation` com `0` (regra da seção 1.4 do enunciado)
4. Traduz cada comando da AST para Python, respeitando a indentação de blocos `if/else`

### 4.5 Runtime (`obsact_runtime.py`)

Implementa as funções obrigatórias da seção 1.3 do enunciado em Python:

```python
def ligar(namedevice)              # imprime "<device> ligado!",    retorna 1
def desligar(namedevice)           # imprime "<device> desligado!", retorna 0
def verificar(namedevice)          # imprime estado atual,          retorna 1 ou 0
def alerta(namedevice, msg, var=None)  # imprime alerta para o device
```

O Python não suporta sobrecarga de função por número de parâmetros, portanto as duas versões de `alerta` do enunciado foram unificadas em uma única função com parâmetro opcional `var=None`. O comportamento é idêntico ao especificado.

Extensão documentada: o runtime mantém um dicionário interno `_estado_dispositivos` para que `verificar()` retorne o estado real do dispositivo (ligado=1 ou desligado=0) com base nas chamadas anteriores de `ligar`/`desligar`, tornando os programas de teste reprodutíveis.

---

## 5. Gramática Final

A gramática abaixo é a utilizada na implementação. As regras marcadas com **[ext]** são extensões em relação à gramática original do enunciado; as demais são implementações diretas das regras originais.

```
PROGRAM      →  DEVICES CMDS

DEVICES      →  DEVICE DEVICES
             |  DEVICE

DEVICE       →  dispositivo : { namedevice }
             |  dispositivo : { namedevice , observation }
             |  dispositivo { namedevice }                    [ext]
             |  dispositivo { namedevice , observation }      [ext]

CMDS         →  termcmd . CMDS
             |  termcmd .
             |  obsact CMDS
             |  obsact

termcmd      →  attrib
             |  act

ATTRIB       →  set observation = VAR
             |  set observation = ACTEXECUTE

OBSACT       →  se OBS entao termcmd .
             |  se OBS entao { CMDS }
             |  se OBS entao termcmd senao termcmd .
             |  se OBS entao { CMDS } senao { CMDS }
             |  se OBS entao { CMDS } senao termcmd .
             |  se OBS entao termcmd senao { CMDS }

OBS          →  VAR oplogic VAR
             |  VAR oplogic VAR && OBS

VAR          →  num
             |  bool
             |  observation
             |  verificar ( namedevice )                      [ext]

ACT          →  ACTEXECUTE
             |  ACTALERT

ACTEXECUTE   →  ACTION namedevice

ACTION       →  ligar | desligar | verificar

ACTALERT     →  enviar alerta ( msg ) namedevice
             |  enviar alerta ( msg , observation ) namedevice
             |  enviar alerta msg namedevice                  [ext]
             |  enviar alerta msg , observation namedevice    [ext]
             |  enviar alerta ( msg ) para todos : DEVICELIST
             |  enviar alerta ( msg , observation ) para todos : DEVICELIST

DEVICELIST   →  namedevice , DEVICELIST
             |  namedevice

oplogic      →  > | < | >= | <= | == | !=
num          →  sequência de dígitos (inteiro não-negativo)
bool         →  True | False
namedevice   →  sequência de letras (sem dígitos ou '_')
observation  →  identificador (letras, dígitos e '_')
msg          →  string entre aspas duplas, máx. 100 caracteres
```

---

## 6. Alterações e Extensões Realizadas na Gramática

### 6.1 Alterações obrigatórias

**Broadcast (seção 1.1 do enunciado):**

Adicionadas as produções:
```
ACTALERT → enviar alerta ( msg ) para todos : DEVICELIST
ACTALERT → enviar alerta ( msg , observation ) para todos : DEVICELIST
DEVICELIST → namedevice , DEVICELIST | namedevice
```

### 6.2 Extensões opcionais (documentadas)

**a) `dispositivo` sem dois-pontos:**

Alguns exemplos do próprio enunciado (seção 1.2) omitem o `:` após `dispositivo`. Para acomodar esses casos sem erro sintático, foram adicionadas produções equivalentes sem o token `COLON`.

**b) Blocos com chaves `{ }`:**

A gramática original não tem delimitador de bloco para o corpo do `se`. Isso é inerentemente ambíguo para LALR(1): ao ver um `.`, o parser não consegue decidir (com 1 token de lookahead) se aquele ponto fecha o bloco ou encerra um comando dentro dele. A solução adotada: corpo com um único comando segue a forma original (`se OBS entao CMD.`); corpo com múltiplos comandos usa chaves (`se OBS entao { CMD. CMD. }`).

**c) `enviar alerta` sem parênteses:**

Alguns exemplos do enunciado usam `enviar alerta "msg" device` sem parênteses em torno da mensagem. Foram adicionadas as produções correspondentes.

**d) `verificar(namedevice)` como VAR:**

A gramática original restringe o lado esquerdo de uma condição OBS a `observation`. No entanto, exemplos do enunciado usam `se verificar(umidificador) == 0 entao ...` sem atribuição intermediária. A produção `VAR → verificar ( namedevice )` foi adicionada para permitir esse uso diretamente.

**e) Comentários de linha com `#`:**

Tokens iniciados por `#` são ignorados pelo lexer, permitindo comentários no código ObsAct.

---

## 7. O que Funciona

- Compilação completa de programas ObsAct para Python
- Todas as construções da gramática original: `dispositivo`, `set`, `se/entao/senao`, `ligar`, `desligar`, `verificar`, `enviar alerta`
- Condições com múltiplos `&&` encadeados
- Broadcast (`enviar alerta ... para todos: nd1, nd2`)
- Blocos aninhados (`se` dentro de `se`)
- Análise semântica com detecção de device não declarado e `namedevice` inválido
- Inicialização de todas as `observation` com `0`
- 20 casos de teste válidos compilam e executam corretamente
- 5 casos de teste inválidos são rejeitados com mensagem de erro clara

---

## 8. O que Não Funciona / Limitações Conhecidas

- A sintaxe `set { namedevice, observation } = VAR` (presente em um exemplo da seção 1.2 do enunciado) **não foi implementada**, pois não faz parte da gramática formal definida no enunciado. Os exemplos de teste foram adaptados para usar `set observation = VAR` equivalente.
- Mensagens de alerta com espaço no final da string somam um espaço duplo ao ser concatenadas com a observation (e.g., `"Temperatura em "` + `" "` + `40` → `"Temperatura em  40"`). Isso é consequência direta do conteúdo da string fornecido pelo programador ObsAct.

---

## 9. Casos de Teste

### Testes válidos (`exemplos/`)

| Arquivo | O que testa |
|---|---|
| ex1.obsact | `set`, `se...entao` simples, `ligar` |
| ex2.obsact | `se` com bloco `{}`, `verificar()` no `set`, `se` aninhado |
| ex3.obsact | broadcast `para todos` com observation concatenada |
| ex4.obsact | `alerta` simples, `se...entao...senao` em linha única |
| ex5.obsact | `se` aninhado com bloco, `verificar()` diretamente na condição |
| ex6.obsact | observation sem `set` — deve iniciar em `0` |
| ex7.obsact | `ligar` direto, sem `se` |
| ex8.obsact | `desligar` direto |
| ex9.obsact | `alerta` com parênteses, mensagem simples |
| ex10.obsact | `alerta` com observation concatenada |
| ex11.obsact | `dispositivo` sem `:` (extensão de tolerância) |
| ex12.obsact | `alerta` sem parênteses (extensão) |
| ex13.obsact | broadcast com observation concatenada e múltiplos devices |
| ex14.obsact | `&&` com 3 condições encadeadas |
| ex15.obsact | `ligar` e `desligar` sequenciais no mesmo programa |
| ex16.obsact | operador relacional `<=` |
| ex17.obsact | operador relacional `!=` |
| ex18.obsact | operador relacional `>=` |
| ex19.obsact | `se { bloco } senao { bloco }` com múltiplos comandos |
| ex20.obsact | resultado de `verificar()` armazenado e usado em `se` |

### Testes inválidos (`exemplos_invalidos/`)

| Arquivo | Tipo de erro | Descrição |
|---|---|---|
| erro1_falta_ponto.obsact | Sintático | Comando sem `.` no final |
| erro2_device_nao_declarado.obsact | Semântico | Device usado sem ter sido declarado |
| erro3_namedevice_com_numero.obsact | Semântico | `namedevice` contém dígito (`sensor1`) |
| erro4_token_invalido.obsact | Léxico/Sintático | Caractere inválido `@@@` no código |
| erro5_chave_nao_fechada.obsact | Sintático | Bloco `{` aberto sem fechar |
