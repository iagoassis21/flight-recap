# Retrospectiva de voos em vídeo ✈️

Prompt para criar com o [Claude](https://claude.ai) um vídeo vertical com os seus voos do ano: um globo 3D com imagens de satélite, as siglas dos aeroportos e um avião seguindo cada rota.

**[Abrir a página com o botão de copiar o prompt](https://iagoassis21.github.io/flight-recap/)**

![Quadros de um vídeo gerado com os voos de exemplo](exemplo.jpg)

O vídeo é gerado por código, sem app de edição. Há dois jeitos de fazer o seu:

1. **[Com o prompt](#com-o-prompt):** o Claude encontra seus voos e cria o vídeo para você.
2. **[Com o código](#com-o-código):** você preenche um arquivo com seus voos e gera o vídeo no computador.

# Com o prompt

## O que você precisa

- Uma conta no Claude, em uma conversa em que ele consiga executar código e criar arquivos
- Seus voos, de uma destas formas:
  - Gmail e Google Agenda conectados ao Claude
  - prints de um app de voos
  - uma lista digitada por você

## Como usar

1. Copie o prompt abaixo.
2. Troque o que está entre `[colchetes]`.
3. Se tiver, anexe prints dos seus voos ou um vídeo de referência.
4. Confira a lista de voos antes de aprovar o vídeo.
5. Peça ajustes até ficar do seu jeito.

## Prompt

```text
Crie um vídeo com a retrospectiva dos meus voos de [ANO] para eu postar no Instagram.

VOOS
- Procure meus voos no Gmail e na Google Agenda. [Ou: use os prints anexados / use a lista abaixo.]
- Inclua as conexões, cada trecho como um voo separado.
- Desconsidere voos cancelados e use o voo remarcado no lugar.
- Em voos compartilhados (codeshare), considere a companhia que operou o voo.
- Antes de criar o vídeo, me mostre a lista com data, número do voo, origem e destino, e diga o que você não conseguiu confirmar.

FORMATO
- Vertical, 1080x1920, 30 fps, MP4.
- Cerca de [30] segundos.
- Sem som, porque vou colocar a música no Instagram.
- Sem título no topo. Deixe os textos longe das áreas cobertas pela interface do Instagram.

GLOBO
- Globo 3D realista com imagens de satélite de uso livre, como o Blue Marble da NASA, em alta resolução.
- Câmera inclinada, mostrando a curvatura da Terra e um brilho de atmosfera.
- Aproxime nos voos curtos e afaste nos voos longos.
- Durante cada voo, deixe a câmera quase parada, para o avião atravessar a tela.
- Destaque o contorno do país quando eu chegar nele.

ROTAS E AVIÃO
- O avião deve ficar sempre na ponta da linha, do começo ao fim de cada trecho.
- Linha em arco sobre o globo, com uma cor por viagem, e o trajeto que falta pontilhado.
- Modele os aviões em 3D, com formato e cores de acordo com a companhia, sem usar logotipos.
- Use o modelo que aparece na reserva de cada voo. Se não aparecer, use um que a companhia opere nessa distância e me diga quais você escolheu assim. Exemplos:
  - LATAM: A320 nos voos curtos e Boeing 787 nos longos
  - GOL: Boeing 737
  - Azul: Embraer E2 ou A320 nos voos curtos e A330 nos longos
  - TAP: A320 nos voos curtos e A330 nos longos
  - American Airlines: Boeing 737 ou A320 nos voos curtos e Boeing 777 ou 787 nos longos
  - Japan Airlines: Boeing 737 nos voos curtos e A350 nos longos
  - [outra companhia]: [modelo]

TEXTOS
- Em cada aeroporto, uma etiqueta com a bandeira do país, a sigla IATA e a cidade.
- Embaixo, o mês, o número do voo ("voo 5 de 23") e um contador de km.
- No final, um resumo com km totais, voltas ao redor da Terra, voos, aeroportos e países.

PRIVACIDADE
- Não mostre código de reserva, número de fidelidade, hotel nem outros dados pessoais.

REVISÃO
- Antes de entregar, confira quadros de todos os voos: o avião está na linha? As etiquetas estão legíveis? Os números batem com a lista?
```

## Ajustes que valem pedir

- "Deixe o vídeo mais curto."
- "Mude as cores das rotas."
- "Troque o avião do trecho [GRU–LAX] por um [787-9]."
- "Use este vídeo como referência de estilo."

# Com o código

## O que instalar

- Python 3.10 ou mais novo
- ffmpeg, um compilador C e a biblioteca cairo:
  - Ubuntu ou Debian: `sudo apt install ffmpeg gcc libcairo2 python3-venv`
  - macOS: `brew install ffmpeg cairo` e `xcode-select --install`
  - Windows: use o [WSL](https://learn.microsoft.com/windows/wsl/install) com Ubuntu e siga os passos do Ubuntu
- Cerca de 1,5 GB livre em disco

O código foi testado no Linux.

## Como gerar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python baixar_dados.py       # só na primeira vez
python gerar.py --previa     # salva previa.jpg, com um quadro por voo
python gerar.py              # salva retrospectiva.mp4
```

## Seus voos

Edite o `voos.json`. O arquivo do repositório traz voos fictícios, só como exemplo.

| Campo | O que é |
| --- | --- |
| `casa` | Sigla do aeroporto de onde você costuma sair. Cada saída de casa começa uma viagem nova, com outra cor. |
| `velocidade` | `1.0` é o padrão. Use `1.3` para um vídeo mais curto e `0.8` para um mais longo. |
| `nomes` | Troca o nome de uma cidade na etiqueta, como `"HND": "Tóquio"`. |
| `companhias` | Opcional. Cores de uma companhia que não está na lista abaixo, ou para trocar as de uma que está: `cauda`, `detalhe` e `motor`. |
| `voos` | Lista em ordem, com `data`, `de`, `para`, `companhia` e `aviao`. |

O campo `aviao` é opcional. Sem ele, o código escolhe um modelo que a companhia costuma usar: um em voos de até 5.000 km e outro nos mais longos.

### Modelos de avião

| Código | Use para |
| --- | --- |
| `A320` | Família A320 (A319, A320 e A321) e, por aproximação, A220 |
| `B737` | Boeing 737, incluindo o MAX |
| `E2` | Embraer E2 e, por aproximação, E190 e E195 |
| `A330` | Airbus A330, incluindo o neo |
| `A350` | Airbus A350 |
| `B787` | Boeing 787 |
| `B777` | Boeing 777 e, por aproximação, 767 |

Ainda não há modelo de quatro motores (A380, 747) nem turboélice (ATR).

### Companhias

Escreva o nome como está na tabela. Uma companhia fora da lista também funciona, com cores neutras. As frotas mudam com o tempo, então prefira o modelo que aparece na sua reserva. Para incluir uma companhia, edite o `companhias.json`.

| Companhia | Modelos |
| --- | --- |
| LATAM | A320, B787, B777 |
| GOL | B737 |
| Azul | E2, A320, A330 |
| Aerolíneas Argentinas | B737, A330, E2 |
| Avianca | A320, B787 |
| Copa Airlines | B737 |
| Sky Airline | A320 |
| JetSmart | A320 |
| Aeromexico | B737, B787, E2 |
| Volaris | A320 |
| American Airlines | B737, A320, B787, B777 |
| Delta | A320, B737, A330, A350 |
| United | B737, A320, B787, B777 |
| JetBlue | A320 |
| Southwest | B737 |
| Alaska Airlines | B737, B787 |
| Air Canada | A320, B737, A330, B787, B777 |
| TAP | A320, A330 |
| Iberia | A320, A330, A350 |
| Air Europa | B737, B787 |
| Air France | A320, A330, A350, B787, B777 |
| KLM | B737, A320, E2, A330, B787, B777 |
| Lufthansa | A320, A330, A350, B787 |
| Swiss | A320, A330, A350, B777 |
| ITA Airways | A320, A330, A350 |
| British Airways | A320, A350, B787, B777 |
| Ryanair | B737 |
| easyJet | A320 |
| Vueling | A320 |
| Wizz Air | A320 |
| Turkish Airlines | A320, B737, A330, A350, B787, B777 |
| Emirates | B777, A350 |
| Qatar Airways | A320, A330, A350, B787, B777 |
| Etihad | A320, A350, B787, B777 |
| Ethiopian Airlines | B737, A350, B787, B777 |
| Royal Air Maroc | B737, B787 |
| Japan Airlines | B737, B787, A350, B777 |
| ANA | A320, B737, B787, B777 |
| Singapore Airlines | B737, A350, B787, B777 |
| Korean Air | A320, B737, A330, A350, B787, B777 |
| Qantas | B737, A320, A330, B787 |

Se o seu repositório for público, lembre que o `voos.json` mostra onde você esteve e quando. Para não publicar seus voos, salve em outro arquivo fora do repositório e rode `python gerar.py caminho/meus-voos.json`.

## Arquivos

| Arquivo | O que faz |
| --- | --- |
| `index.html` | Página do prompt. Ao mudar o prompt aqui, mude lá também |
| `gerar.py` | Gera a prévia e o vídeo |
| `companhias.json` | Cores e modelos de cada companhia |
| `baixar_dados.py` | Baixa e prepara mapas, aeroportos e fontes |
| `src/roteiro.py` | Lê os voos e define o tempo e a câmera |
| `src/desenho.py` | Desenha rotas, etiquetas e textos |
| `src/avioes.py` | Modelos 3D dos aviões |
| `src/globo.c` e `src/aviao.c` | Partes pesadas, em C |

# Antes de postar

- A distância é calculada em linha reta entre os aeroportos, então o voado de verdade é um pouco maior.
- Com o prompt, o resultado muda a cada execução. Espere pedir alguns ajustes.
- Confira se nenhum dado pessoal aparece no vídeo nem nos arquivos que você publicar.

# Créditos

- Imagens de satélite: [NASA Blue Marble](https://visibleearth.nasa.gov/collection/1484/blue-marble), nos tiles de [map-jr/natural-earth-tiles](https://github.com/map-jr/natural-earth-tiles)
- Fronteiras e litoral: [Natural Earth](https://www.naturalearthdata.com/)
- Aeroportos: [OurAirports](https://ourairports.com/data/)
- Bandeiras: [Noto Emoji](https://github.com/googlefonts/noto-emoji)
- Fonte: [Inter](https://rsms.me/inter/)
- Código e vídeo criados com o [Claude](https://claude.ai), da Anthropic

Os aviões usam só cores inspiradas nas companhias, sem logotipos. Este projeto não tem ligação com nenhuma delas.
