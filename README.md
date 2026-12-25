# ReTurn

**Cada turno conta. Cada escolha pode mudar o resultado da batalha.**

## Sobre o jogo

ReTurn é um jogo de combate por turnos desenvolvido em Python com a biblioteca Pyxel. Com estética em pixel art e ambientação medieval, o projeto combina estratégia, evolução de personagem e gerenciamento de recursos em uma experiência inspirada em roguelikes.

O jogador precisa superar uma sequência de **20 ondas de inimigos**, escolhendo quando atacar, defender, utilizar itens ou tentar fugir. Ao vencer os confrontos, recebe experiência, ouro e possíveis itens, que ajudam a enfrentar desafios cada vez mais difíceis.

Os inimigos comuns e elites são sorteados entre os tipos disponíveis, enquanto os chefes aparecem em encontros definidos. Essa combinação oferece variedade entre as partidas e permite aprender os padrões de combate.

## Capturas e Gameplay

<p align="center">
  <img src="docs/media/gameplay_battle.gif" alt="Gameplay de combate por turnos em ReTurn" width="520" />
</p>

| Menu principal | Batalha (Onda 1) |
| :---: | :---: |
| ![Menu principal](docs/media/screen_menu.png) | ![Batalha em ReTurn](docs/media/screen_battle.png) |

| Loja pré-chefe | Chefe Colosso (Onda 5) |
| :---: | :---: |
| ![Loja pré-chefe](docs/media/screen_shop.png) | ![Chefe Colosso](docs/media/screen_boss.png) |

## Objetivo e funcionamento

O objetivo é sobreviver até a última onda e derrotar o chefe final.

A campanha é organizada em quatro blocos de cinco encontros. Cada bloco contém três inimigos comuns, um elite e um chefe.

| Onda | Chefe |
|---|---|
| 5 | Colosso |
| 10 | Sentinela |
| 15 | Espadachim |
| 20 | Comandante |

Antes de cada chefe, o jogador pode visitar a loja para comprar, vender e preparar itens. Após derrotar os chefes das ondas 5, 10 e 15, recupera parte da vida para continuar a jornada.

Durante o combate, a velocidade determina quem age primeiro, e a sorte funciona como critério de desempate. Os inimigos seguem padrões de ações que podem incluir ataques, defesa, preparação de golpes fortes e recuperação entre ataques.

A ação de defender reduz o dano do próximo golpe recebido e, caso o personagem sobreviva, concede um bônus para seu próximo ataque.

Ao acumular experiência suficiente, o personagem sobe de nível e recebe pontos para distribuir entre vida, ataque, defesa, velocidade e sorte.

## Principais recursos

- Combate por turnos com quatro opções: atacar, usar item, defender e fugir.
- Inimigos comuns e elites aleatórios, com características e padrões diferentes.
- Chefes fixos a cada cinco ondas.
- Evolução de personagem com distribuição de atributos.
- Inventário com armas, armaduras, consumíveis e totens.
- Loja com compra, venda e preparação de itens.
- Animações de combate e atualização visual das barras de vida.
- Fundos próprios para menu, loja, batalhas e encerramento.
- Menu com opções para iniciar, consultar regras e sair.
- Registro local dos resultados e das estatísticas das partidas.

Quando uma fuga é bem-sucedida, a batalha fica suspensa e pode ser retomada pelo menu enquanto o jogo permanece aberto. O histórico de partidas registra resultados; ele não funciona como salvamento de uma campanha em andamento.

## Controles

| Tela ou situação | Comando |
|---|---|
| Navegar pelo menu | Setas para cima e para baixo |
| Confirmar uma opção do menu | Enter, Espaço ou Z |
| Trocar páginas das regras | Setas para esquerda e para direita |
| Fechar as regras | Esc ou X |
| Iniciar uma rodada de combate | Enter, Espaço ou Z |
| Selecionar uma ação de combate | Setas direcionais |
| Confirmar uma ação de combate | Enter, Espaço ou Z |
| Fechar a seleção de itens | Esc ou X |
| Trocar abas da loja | Setas para esquerda e para direita |
| Selecionar um item na loja | Setas para cima e para baixo |
| Confirmar uma operação na loja | Enter, Espaço ou Z |
| Sair da loja e enfrentar o chefe | C |
| Escolher um atributo ao subir de nível | Setas para cima e para baixo |
| Adicionar ou retirar pontos de um atributo | Setas para direita e para esquerda |
| Confirmar a distribuição completa dos pontos | Enter, Espaço ou Z |
| Avançar após uma vitória de onda ou voltar ao menu no encerramento | Enter, Espaço ou Z |

## Tecnologias utilizadas

- **Python:** linguagem responsável pela lógica e pela organização do projeto.
- **Pyxel:** criação da janela, leitura dos comandos, desenho das telas e animações.
- **Pillow:** processamento das imagens PNG e adaptação dos recursos visuais.
- **JSON:** armazenamento local do histórico de partidas.

## Como executar

Com o Python instalado, abra o terminal na pasta que contém `main.py`.

Crie e ative um ambiente virtual no Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Instale as dependências e execute:

```bash
python -m pip install -r requirements.txt
python -m return_game
```

Também é possível executar diretamente por `python main.py`. Para rodar a suíte de testes automatizados:

```bash
python -m unittest discover -s tests -v
```

Mantenha a estrutura de pastas do projeto, incluindo os sprites e as quatro imagens de fundo dentro de `assets`.

## Conceitos STEAM utilizados

STEAM integra cinco áreas do conhecimento: **Ciências, Tecnologia, Engenharia, Artes e Matemática**. No ReTurn, essas áreas se relacionam por meio das regras do jogo, da programação, da composição visual e da análise das partidas.

### S — Science: Ciências

A dimensão científica aparece na possibilidade de investigar o comportamento do jogo por meio de observação, hipóteses e experimentação.

Uma pergunta possível é: **investir em defesa permite sobreviver por mais ondas do que investir apenas em ataque?**

Para investigar essa hipótese, é possível realizar várias partidas, variar a distribuição dos atributos e comparar os resultados. Como existem elementos aleatórios, repetir o experimento ajuda a distinguir tendências de resultados ocasionais.

O jogo registra informações como duração da partida, ondas vencidas, ações realizadas, dano recebido e movimentações de ouro. Esses dados podem apoiar análises sobre dificuldade, estratégias e balanceamento.

Assim, o projeto oferece uma base para exercitar o método científico, sem pressupor que uma estratégia seja melhor antes de observar os resultados.

### T — Technology: Tecnologia

A tecnologia está presente na transformação das regras e ideias em um sistema interativo.

Python implementa os personagens, os cálculos de combate, o inventário e a progressão. O Pyxel conecta essa lógica aos comandos do jogador e à apresentação visual, utilizando um ciclo contínuo de atualização e desenho.

O Pillow prepara imagens e adapta suas cores à paleta utilizada pelo jogo. O formato JSON permite registrar os resultados das partidas para consulta posterior.

Esses recursos permitem trabalhar conceitos como programação, representação de dados, processamento de imagens e interação entre usuário e software.

### E — Engineering: Engenharia

A engenharia aparece na organização do projeto em componentes com responsabilidades definidas.

As entidades representam personagens e itens; os sistemas concentram regras como combate, progressão e comércio; as cenas organizam as diferentes telas; e os arquivos de dados reúnem parâmetros de balanceamento.

Essa divisão facilita localizar problemas e modificar uma regra sem precisar reescrever todo o jogo.

O projeto também separa a resolução das ações de combate de sua apresentação visual. Dessa forma, o cálculo do dano e a animação do ataque possuem responsabilidades distintas.

Validações de saldo, estoque, limite de compra e distribuição de pontos exemplificam a construção de regras que mantêm o funcionamento consistente.

### A — Arts: Artes

As artes contribuem para a identidade visual, a ambientação e a comunicação com o jogador.

A estética em pixel art, os personagens medievais e os cenários ajudam a construir o universo de ReTurn. A escolha de cores, o alinhamento dos textos e o destaque da opção selecionada tornam os menus mais legíveis.

As animações de ataque e defesa, as barras de vida e as mensagens de combate comunicam as consequências das ações. Esses elementos permitem perceber o que aconteceu durante uma rodada e orientam a próxima decisão.

A criação visual também envolve adaptar imagens à resolução e à paleta do jogo, conciliando expressão artística e limitações técnicas.

### M — Mathematics: Matemática

A matemática sustenta o combate, a progressão e a economia.

No combate, ataque e defesa participam de uma fórmula de redução de dano. Para um ataque comum, antes dos demais modificadores e do arredondamento:

```text
dano = ataque_total × 10 / (10 + defesa_total)
```

Por exemplo, um ataque total de 10 contra uma defesa total de 10 resulta em 5 pontos de dano, antes de outros efeitos.

O resultado pode ser ajustado por defesa ativa, golpes fortes e contra-ataques. O sistema também aplica arredondamento e limita a perda de vida ao HP disponível.

Outros conceitos matemáticos utilizados incluem:

- **Probabilidade:** sorteio de inimigos, obtenção de itens e tentativas de fuga.
- **Porcentagem:** recuperação de vida, modificadores de atributos e valores de venda.
- **Progressão aritmética:** a experiência necessária para subir de nível aumenta conforme o nível atual.
- **Interpolação linear:** cálculo gradual dos atributos dos inimigos entre referências de dificuldade.
- **Distribuição de recursos:** escolha de como gastar ouro e pontos de atributos.
- **Geometria e proporção:** posicionamento, centralização e escala dos elementos visuais.

Esses conceitos fazem com que as decisões do jogador tenham consequências calculáveis e permitem ajustar a dificuldade de maneira organizada.

## Organização do projeto

| Caminho | Responsabilidade |
|---|---|
| `main.py` / `return_game/__main__.py` | Pontos de entrada do jogo (`python main.py` ou `python -m return_game`) |
| `return_game/core/` | Núcleo puro de regras (sem Pyxel/Pillow): configurações, entidades, combate, progressão, loja e campanha |
| `return_game/ui/` | Camada de apresentação em Pyxel: assets (sprites/fundos), animações, cena de batalha e telas |
| `return_game/app.py` | Integração entre `core` e `ui`, loop do Pyxel e transições entre telas |
| `assets/` | Sprites e imagens de fundo |
| `data/` | Histórico local de partidas (`matches.json`) |
| `tests/` | Testes automatizados do núcleo e de integração da interface |

## Proposta educacional

ReTurn reúne programação, raciocínio lógico, planejamento, criação visual e análise de dados em um projeto prático.

Seu desenvolvimento permite estudar como decisões técnicas e artísticas influenciam a experiência do jogador. Durante as partidas, a relação entre atributos, recursos e probabilidades incentiva a observação de padrões e a adaptação de estratégias.

## Créditos e Licença

### Sprites e assets

- Os sprites medievais em pixel art dos personagens (`assets/Black Units/`, `assets/Blue Units/`, `assets/Purple Units/`, `assets/Red Units/` e `assets/Yellow Units/`) pertencem ao pacote **[Tiny Swords](https://pixelfrog-assets.itch.io/tiny-swords)**, criado por **Pixel Frog**.

### Licença

- O código-fonte deste projeto é distribuído sob a licença **MIT** — veja [LICENSE](LICENSE).
- Os assets visuais de terceiros permanecem sujeitos às respectivas licenças de seus autores originais.
