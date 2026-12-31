# Retrospectiva de voos em vídeo ✈️

Crie um vídeo vertical com as suas viagens do ano, pronto para o Instagram: um globo 3D com imagens de satélite, cada trajeto percorrido por um avião ou outro transporte em 3D, os pontos turísticos por onde você passou e o total de quilômetros no final.

**[Abrir a página com o botão de copiar o prompt](https://iagoassis21.github.io/flight-recap/)**

![Quadros de um vídeo gerado com as viagens de exemplo](exemplo.jpg)

O vídeo é gerado por código, sem app de edição. Há dois jeitos de fazer o seu:

1. **[Com o prompt](#com-o-prompt):** o Claude encontra seus voos e cria o vídeo para você.
2. **[Com o código](#com-o-código):** você preenche um arquivo com seus voos e gera o vídeo no computador.

## Nesta página

- [O que aparece no vídeo](#o-que-aparece-no-vídeo)
- [Com o prompt](#com-o-prompt): [o que você precisa](#o-que-você-precisa), [como usar](#como-usar), [prompt](#prompt), [ajustes](#ajustes-que-valem-pedir) e [problemas comuns](#problemas-comuns)
- [Com o código](#com-o-código): [instalação](#o-que-instalar), [como gerar](#como-gerar), [suas viagens](#suas-viagens), [transportes](#outros-transportes), [pontos turísticos](#pontos-turísticos), [aviões](#modelos-de-avião) e [companhias](#companhias)
- [Como mudar o projeto](#como-mudar-o-projeto)
- [Antes de postar](#antes-de-postar)
- [Créditos](#créditos)

# O que aparece no vídeo

- **Globo 3D** com imagens de satélite da NASA. A câmera se aproxima nos trechos curtos e se afasta nos longos.
- **Oito transportes em 3D**, sempre na ponta da linha. O avião usa o formato do modelo e as cores da companhia, sem logotipos.
- **24 pontos turísticos em 3D**, como o Cristo Redentor, a Torre Eiffel e as Pirâmides de Gizé. Cada um aparece na primeira vez que você chega à cidade.
- **Etiquetas** com a bandeira, a sigla do aeroporto e a cidade.
- **Contador** com o mês, o número do voo e os quilômetros.
- **Resumo no final:** quilômetros, voltas ao redor da Terra, voos, outros trechos, aeroportos e países.

![Avião, trem-bala, trem, carro, ônibus, navio, helicóptero e balão em 3D](transportes.jpg)

O arquivo sai em MP4 vertical, 1080x1920, 30 quadros por segundo e sem som, para você pôr a música no Instagram. A duração depende do número de trechos: 26 trechos com pontos turísticos em 6 cidades dão cerca de 40 segundos, e dá para acelerar.

# Com o prompt

## O que você precisa

- Uma conta no Claude, em uma conversa em que ele consiga executar código e criar arquivos
- Acesso à rede ligado no Claude, para ele abrir este repositório: em Configurações, Capabilities, ative **Allow network egress**
- Seus voos, de uma destas formas:
  - Gmail e Google Agenda conectados ao Claude
  - prints de um app de voos
  - uma lista digitada por você
- Os trechos em outros transportes, que não costumam estar no e-mail

## Como usar

1. Copie o prompt na [página](https://iagoassis21.github.io/flight-recap/) ou logo abaixo, e cole em uma conversa nova. Na página, você escolhe o ano, de onde vêm os voos e a duração, e o texto se ajusta sozinho.
2. Se quiser, troque o que está entre `[colchetes]`. O que você deixar, o Claude pergunta.
3. Se tiver, anexe prints dos seus voos ou um vídeo de referência.
4. Confira a lista de voos antes de aprovar o vídeo e escolha os pontos turísticos.
5. Espere o vídeo, que leva alguns minutos, e peça ajustes até ficar do seu jeito.

## Prompt

```text
Crie um vídeo com a retrospectiva dos meus voos de [ANO] para eu postar no Instagram.

COMO FAZER
- Use o gerador pronto deste repositório, em vez de criar outro do zero: https://github.com/iagoassis21/flight-recap
- Clone o repositório, leia o CLAUDE.md e siga o passo a passo. O arquivo exemplo.jpg mostra como o vídeo deve ficar.
- Se não conseguir acessar o repositório, me avise e explique como liberar o acesso, antes de tentar de outro jeito.
- As instruções abaixo dizem o que eu quero no vídeo. O gerador já faz a maior parte.

PERGUNTAS
- O que ainda estiver entre [colchetes] eu não preenchi: é só exemplo. Me pergunte antes de começar.
- Se você tiver como mostrar caixas de opções para eu clicar, use. Se não tiver, faça uma lista curta e numerada.
- Pergunte só o que faltar: o ano, de onde tirar os voos, se tive trechos em outros transportes e a duração do vídeo.
- Com a lista de voos pronta, sugira pontos turísticos das cidades por onde passei, também em caixas de opções, e me deixe escrever outros.

VOOS
- Procure meus voos no Gmail e na Google Agenda. [Ou: use os prints anexados / use a lista abaixo.]
- Inclua as conexões, cada trecho como um voo separado.
- Desconsidere voos cancelados e use o voo remarcado no lugar.
- Em voos compartilhados (codeshare), considere a companhia que operou o voo.
- Inclua também meus trechos em outros transportes: [Paris para Londres de trem-bala, Santos para o Rio de Janeiro de navio, passeio de balão na Capadócia / nenhum]
- Antes de criar o vídeo, me mostre a lista com data, número do voo, origem e destino, e diga o que você não conseguiu confirmar.

FORMATO
- Vertical, 1080x1920, 30 fps, MP4.
- Cerca de [30] segundos.
- Sem som, porque vou colocar a música no Instagram.
- Sem título no topo. Deixe os textos longe das áreas cobertas pela interface do Instagram.

GLOBO
- Globo 3D realista com imagens de satélite de uso livre, como o Blue Marble da NASA, em alta resolução.
- Câmera inclinada, mostrando a curvatura da Terra e um brilho de atmosfera.
- Aproxime nos trechos curtos e afaste nos longos. Nos trechos curtos em outros transportes, chegue bem mais perto.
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

OUTROS TRANSPORTES
- Use um trem-bala, trem, carro, ônibus, navio, helicóptero ou balão em 3D no lugar do avião, conforme o trecho.
- Trem, carro, ônibus e navio vão rentes ao chão ou à água, sem arco. O navio contorna a costa, sem passar por cima da terra.
- Passeio de balão ou helicóptero que sai e volta para o mesmo lugar vira uma volta sobre a cidade.
- Se a cidade não tiver aeroporto, mostre só a bandeira e o nome.

PONTOS TURÍSTICOS
- Na primeira vez que eu chegar em cada uma destas cidades, mostre os pontos turísticos dela em 3D, em pé sobre o mapa, por pouco mais de 1 segundo: [Paris: Torre Eiffel; Rio de Janeiro: Cristo Redentor e Maracanã]
- Eles crescem, giram devagar e somem antes do próximo trecho. Se forem dois ou mais na mesma cidade, ficam juntos, em tamanho que caiba na tela. Não repita quando eu voltar à cidade.
- Se o repositório não tiver algum deles, modele no mesmo estilo e me mostre uma imagem antes de gerar o vídeo.

TEXTOS
- Em cada aeroporto, uma etiqueta com a bandeira do país, a sigla IATA e a cidade.
- Embaixo, o mês, o número do voo ("voo 5 de 23") ou o transporte ("trem-bala") e um contador de km.
- No final, um resumo com km totais, voltas ao redor da Terra, voos, outros trechos, aeroportos e países.

PRIVACIDADE
- Não mostre código de reserva, número de fidelidade, hotel nem outros dados pessoais.

REVISÃO
- Antes de entregar, confira quadros de todos os trechos: o avião ou outro transporte está na linha? Os pontos turísticos aparecem uma vez só? As etiquetas estão legíveis? Os números batem com a lista?
```

## Ajustes que valem pedir

- "Deixe o vídeo mais curto."
- "Mude as cores das rotas."
- "Troque o avião do trecho [GRU–LAX] por um [787-9]."
- "Mostre a [Sagrada Família] quando eu chegar em [Barcelona]."
- "Use este vídeo como referência de estilo."

## Problemas comuns

| O que aconteceu | O que fazer |
| --- | --- |
| O Claude não abriu o repositório ou não instalou os pacotes | Ative **Allow network egress** nas configurações dele, em Capabilities, e comece uma conversa nova |
| O Claude diz que não consegue gerar o vídeo | A conversa precisa executar código e criar arquivos. A conversa anônima não serve |
| Faltou um voo | Mande um print ou escreva o trecho. Nem toda reserva chega ao e-mail |
| O navio passou por cima da terra | Peça para ele contornar a costa |
| O avião saiu todo branco | A companhia não está na lista. Diga as cores dela |
| O vídeo ficou diferente do exemplo | O resultado pode mudar um pouco a cada vez. Diga o que ajustar na mesma conversa |

# Com o código

## O que instalar

- Python 3.10 ou mais novo
- Um compilador C e a biblioteca cairo:
  - Ubuntu ou Debian: `sudo apt install gcc libcairo2 python3-venv`
  - macOS: `brew install cairo` e `xcode-select --install`
  - Windows: use o [WSL](https://learn.microsoft.com/windows/wsl/install) com Ubuntu e siga os passos do Ubuntu
- Cerca de 1,5 GB livre em disco

Os mapas, as fontes e as bandeiras já vêm no repositório. O código foi testado no Linux.

## Como gerar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python gerar.py --previa     # salva previa.jpg, com um quadro por trecho
python gerar.py              # salva retrospectiva.mp4
```

A primeira execução monta o globo e demora cerca de um minuto a mais. Depois, o tempo depende dos núcleos do processador: com 2, um vídeo de 40 segundos leva uns 7 minutos.

| Opção | O que faz |
| --- | --- |
| `python gerar.py meus-voos.json` | Usa outro arquivo de viagens |
| `-o meu-video.mp4` | Escolhe o nome do vídeo |
| `--previa` | Salva só `previa.jpg`, para conferir antes |
| `--ponto rio` | Salva `ponto.jpg` com um ponto turístico visto de quatro lados |
| `--processos 2` | Limita os núcleos usados. Diminua se faltar memória |

## Suas viagens

Edite o `voos.json`. O arquivo do repositório traz viagens fictícias, com os oito transportes, e gera o vídeo de exemplo. Um arquivo simples fica assim:

```json
{
  "casa": "GRU",
  "velocidade": 1.0,
  "nomes": {"GRU": "São Paulo", "CDG": "Paris"},
  "lugares": {"Londres": {"lat": 51.53, "lon": -0.12, "pais": "GB"}},
  "pontos": {"CDG": "paris", "Londres": "londres"},
  "voos": [
    {"data": "2026-04-02", "de": "GRU", "para": "CDG", "companhia": "LATAM", "aviao": "B787"},
    {"data": "2026-04-09", "de": "CDG", "para": "Londres", "tipo": "trem-bala"},
    {"data": "2026-04-12", "de": "Londres", "para": "CDG", "tipo": "trem-bala"},
    {"data": "2026-04-13", "de": "CDG", "para": "GRU", "companhia": "Air France"}
  ]
}
```

| Campo | O que é |
| --- | --- |
| `casa` | Sigla do aeroporto de onde você costuma sair. Cada saída de casa começa uma viagem nova, com outra cor. |
| `velocidade` | `1.0` é o padrão. Use `1.3` para um vídeo mais curto e `0.8` para um mais longo. |
| `nomes` | Troca o nome de uma cidade na etiqueta, como `"CDG": "Paris"`. |
| `lugares` | Cidades sem aeroporto, com `lat`, `lon` e `pais` (sigla de duas letras). Use o nome da cidade em `de` e `para`. |
| `pontos` | Pontos turísticos de cada cidade: `"CDG": "paris"` ou, para mais de um, `"GIG": ["rio", "sao_januario"]`. Aparecem uma vez, na primeira chegada. |
| `companhias` | Opcional. Cores de uma companhia que não está na lista abaixo, ou para trocar as de uma que está: `cauda`, `detalhe` e `motor`. |
| `voos` | Lista em ordem, com `data`, `de`, `para`, `companhia` e `aviao`. Em outros transportes, use `tipo` no lugar de `companhia` e `aviao`. |

O campo `aviao` é opcional. Sem ele, o código escolhe um modelo que a companhia costuma usar: um em voos de até 5.000 km e outro nos mais longos.

### Outros transportes

O campo `tipo` aceita `trem-bala`, `trem`, `carro`, `ônibus`, `navio`, `helicóptero` e `balão`. Sem ele, o trecho é um voo.

```json
{"data": "2026-04-09", "de": "CDG", "para": "Londres", "tipo": "trem-bala"},
{"data": "2026-01-03", "de": "Santos", "para": "GIG", "tipo": "navio", "via": [[-24.4, -45.6], [-23.6, -43.6]]},
{"data": "2026-06-09", "de": "Capadócia", "para": "Capadócia", "tipo": "balão", "km": 12}
```

- `via`: pontos do caminho, em latitude e longitude. Use para o navio contornar a costa ou para um trajeto por terra não passar por cima da água.
- `km`: opcional. Sem ele, a distância é em linha reta ou, com `via`, a do caminho desenhado.
- Passeio de balão ou helicóptero: repita a cidade em `de` e `para`. Ele dá uma volta sobre a cidade, e só soma km se você informar.

### Pontos turísticos

| Código | O que aparece |
| --- | --- |
| `paris` | Torre Eiffel |
| `londres` | Big Ben e o Parlamento |
| `roma` | Coliseu |
| `nova_york` | Estátua da Liberdade |
| `gize` | Pirâmides de Gizé e a Esfinge |
| `agra` | Taj Mahal |
| `sydney` | Ópera de Sydney |
| `burj_khalifa` | Burj Khalifa, em Dubai |
| `chichen_itza` | Pirâmide de Kukulcán |
| `buenos_aires` | Obelisco |
| `toquio` | Torre de Tóquio |
| `disney` | Castelo da Cinderela, da Disneyland de Tóquio |
| `kyoto` | Portais do santuário Fushimi Inari |
| `osaka` | Castelo de Osaka |
| `universal` | Globo da Universal Studios Japan |
| `rio` | Cristo Redentor |
| `maracana` | Estádio do Maracanã |
| `catedral_rio` | Catedral de São Sebastião |
| `sao_januario` | Estádio de São Januário |
| `porto_alegre` | Usina do Gasômetro |
| `catedral_porto_alegre` | Catedral Madre de Deus |
| `arena_gremio` | Arena do Grêmio |
| `curitiba` | Estufa do Jardim Botânico |
| `arena_baixada` | Arena da Baixada |

Cada cidade acrescenta cerca de 1,2 segundo ao vídeo, mais 0,4 por ponto extra na mesma cidade. A partir de três pontos, os primeiros da lista ficam atrás: deixe ali os mais altos. Para criar outro, escreva uma função em `src/pontos.py`, inclua no dicionário `PONTOS` e confira com `python gerar.py --ponto codigo`.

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

### Suas viagens ficam com você

Se o seu repositório for público, lembre que o `voos.json` mostra onde você esteve e quando. Para não publicar suas viagens, salve em outro arquivo fora do repositório e rode `python gerar.py caminho/meus-voos.json`. O gerador roda no seu computador e não envia seus dados.

# Como mudar o projeto

| Para mudar | Edite | Depois |
| --- | --- | --- |
| Um transporte ou avião | `src/veiculos.py` ou `src/avioes.py` | `python pagina/exportar_modelos.py` |
| Um ponto turístico | `src/pontos.py` | `python gerar.py --ponto codigo` e `python pagina/exportar_modelos.py` |
| As viagens de exemplo | `voos.json` | Gere o vídeo, troque `pagina/exemplo.mp4` e rode `python pagina/exportar_modelos.py --mapa` |
| Só o vídeo, a capa ou o ícone da página | os arquivos em `pagina/` | `python pagina/exportar_modelos.py --versoes` |
| As cores das rotas | `CORES`, em `src/desenho.py` | `python gerar.py --previa` |
| O prompt | `README.md` e `index.html` | Confira se os dois ficaram iguais |

O `exportar_modelos.py` atualiza os modelos 3D e o mapa da página, para ela mostrar o mesmo que o vídeo. Para ver a página no computador, rode `python -m http.server` na pasta do projeto e abra `http://localhost:8000`.

## Arquivos

| Arquivo | O que faz |
| --- | --- |
| `index.html` | Página do prompt. Ao mudar o prompt aqui, mude lá também |
| `pagina/` | Vídeo de exemplo, ícone, modelos 3D e mapa da abertura usados pela página |
| `exemplo.jpg` e `transportes.jpg` | Imagens deste README |
| `gerar.py` | Gera a prévia e o vídeo |
| `voos.json` | Viagens fictícias de exemplo |
| `companhias.json` | Cores e modelos de cada companhia |
| `CLAUDE.md` | Passo a passo que o Claude segue quando você usa o prompt |
| `mapas/` | Imagem de satélite, fronteiras, aeroportos, fontes e bandeiras |
| `preparar.py` | Monta o globo na primeira execução |
| `src/roteiro.py` | Lê os voos e define o tempo e a câmera |
| `src/desenho.py` | Desenha rotas, etiquetas e textos |
| `src/avioes.py` e `src/veiculos.py` | Modelos 3D dos aviões e dos outros transportes |
| `src/pontos.py` | Pontos turísticos em 3D |
| `src/globo.c` e `src/aviao.c` | Partes pesadas, em C |

# Antes de postar

- A distância é calculada em linha reta entre as cidades, então o percurso de verdade é maior, principalmente por terra e por mar.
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
