# 🐍 Snake Evolution — Evolução da Cobrinha

Coma, evolua, sobreviva — um jogo da cobrinha em que você cresce passando
por cinco criaturas: **minhoca → lagarta → lagarto → serpente → dragão** 🐉

Cada evolução muda sua velocidade, os pontos por comida, a cor e as
habilidades. **A cada 5 comidas surge um animal novo**, e o dragão chega
com 20 comidas. Não há vitória final: depois do dragão, continue subindo de
nível e batendo seu recorde.

**Visual:** uma clareira na floresta — grama, terra, pedras e flores —
com um bicho diferente desenhado em cada estágio (minhoca com anéis,
lagarta com manchas e perninhas, lagarto com crista e patas, serpente com
escamas e língua bifurcada, dragão com asas, chifres e fogo), maçãs
brilhantes como comida, sombras suaves e movimento deslizante.

Criado por **Marcelo Sampaio** · Licença MIT

## Como jogar

### Opção 1 — no navegador (sem instalar nada)

Abra o arquivo `index.html` em qualquer navegador moderno (dois cliques,
ou sirva a pasta). Funciona no computador e no celular (com direcional na tela).

### Opção 2 — Python, com janela gráfica (tkinter)

```bash
python3 main.py          # ou: python3 snake_game.py
```

Só precisa do Python 3.8+ — biblioteca padrão, sem instalar pacotes.

### Opção 3 — Python, no terminal (curses)

```bash
python3 main.py --terminal    # ou: python3 snake_terminal.py
```

O tabuleiro diminui sozinho para caber em terminais pequenos.

## Regras

| | |
|---|---|
| **Objetivo** | Comer a comida vermelha para crescer e evoluir. Evite as paredes, o próprio corpo e os obstáculos cinzas. |
| **Vidas** | 3 vidas. Bater na parede, num obstáculo ou em si mesmo custa 1 vida. Com 0 vidas, fim de jogo. |
| **Níveis** | A cada 10 comidas você sobe de nível e surgem 3 obstáculos novos (máx. 24). |
| **Comida dourada** | A partir da Lagarta, aparece comida dourada — vale **50 pontos**, mas some rápido. |
| **Recorde** | A versão do navegador salva seu recorde localmente (só no seu aparelho). |

## Controles

| Tecla | Ação |
|---|---|
| Setas / WASD | Mover |
| `P` | Pausar / continuar |
| `R` | Reiniciar |
| `Espaço` | Dash / arrancada (Serpente e Dragão) |
| `F` | Sopro de fogo (só o Dragão) |
| `Q` | Sair (versão de terminal) |

## Estágios de evolução

| Estágio | Comidas | Velocidade | Pontos / comida | Habilidade |
|---|---|---|---|---|
| 🐛 Minhoca | 0 | 160 ms | 10 | — |
| 🐛 Lagarta | 5 | 140 ms | 10 | Comida dourada aparece (+50) |
| 🦎 Lagarto | 10 | 120 ms | 15 | **Escudo de Parede** — sobrevive a uma batida na parede por vida, e volta |
| 🐍 Serpente | 15 | 100 ms | 20 | **Dash (Espaço)** — velocidade dobrada por um tempo curto, com recarga |
| 🐉 Dragão | 20 | 85 ms | 30 | **Sopro de Fogo (F)** — queima o obstáculo à frente (+5 pts). Mantém Escudo + Dash |

A velocidade também aumenta um pouco a cada nível (nunca mais rápido que 55 ms por passo).

## Estrutura do projeto

```
snake-evolution/
├── index.html              # Versão HTML5/JS — arquivo único, jogável no navegador
├── snake_logic.py          # Regras do jogo, sem interface — usada pelas duas versões Python
├── snake_game.py           # Interface gráfica (tkinter)
├── snake_terminal.py       # Versão de terminal (curses)
├── main.py                 # Ponto de entrada: --terminal p/ terminal, --test p/ testes
├── tests/
│   ├── test_snake_logic.py # 32 testes de unidade (unittest, só biblioteca padrão)
│   └── playtest_html.js    # Playtest da versão HTML em Node (43 verificações)
├── README.md               # Versão em inglês
├── README-pt.md            # Este arquivo (português)
└── LICENSE                 # MIT
```

A lógica Python (`snake_logic.py`) e a lógica JavaScript do `index.html`
seguem as **mesmas regras e os mesmos números**, e as duas têm testes —
então uma correção numa versão pode ser conferida na outra.

## Testes

```bash
python3 -m unittest discover -s tests -v   # Python: 31 testes
node tests/playtest_html.js                 # HTML/JS: 42 verificações, incl. partida simulada de 500 passos
python3 main.py --test                      # mesmos testes Python pelo ponto de entrada
```

Sem pacotes de terceiros: os testes Python usam `unittest` e o playtest
HTML usa o `assert` nativo do Node.

## Licença

MIT — veja [LICENSE](LICENSE). Livre para usar, modificar e compartilhar.
