# Guia para o Claude

Este repositório gera um vídeo vertical (1080x1920, MP4, sem som) com a retrospectiva de viagens de uma pessoa. Se alguém pediu um vídeo assim, use este gerador em vez de escrever outro. O resultado esperado está em `exemplo.jpg` e `pagina/exemplo.mp4`.

Converse no idioma da pessoa. Todos os mapas, fontes e bandeiras já estão em `mapas/`: depois de instalar os pacotes, nada mais usa a internet.

## Passo a passo

1. **Pergunte o que faltar.** O que veio entre [colchetes] no prompt não foi preenchido. Se você tiver uma ferramenta de perguntas com opções clicáveis, use: uma pergunta por assunto, de 2 a 4 opções curtas em cada, sem repetir o que a pessoa já disse. Sem a ferramenta, faça uma lista numerada curta. Sugestão:
   - De qual ano? Este ano, o ano passado.
   - De onde tiro seus voos? Gmail e agenda, prints, lista digitada.
   - Teve trechos em outros transportes? (várias respostas) Trem, carro ou ônibus, navio, balão ou helicóptero. Avise que é só pular se não teve: uma opção "nenhum" acaba marcada junto com as outras. Se teve, peça cidades e datas.
   - Qual duração? Cerca de 20, 30 ou 40 segundos.

   Se a pessoa escolher lista ou prints, espere esse material antes de abrir e-mail ou agenda: pode ser que ele baste. Leia tudo antes de perguntar dos outros transportes e não pergunte o que já está ali.
2. **Monte a lista de trechos** com o que a pessoa enviou (e-mail, agenda, prints ou texto) e peça que ela confirme antes de gerar. Não invente voos, datas nem companhias: pergunte o que faltar.
3. **Instale:** `pip install -r requirements.txt`. Também é preciso ter `gcc` e a biblioteca cairo (`apt install gcc libcairo2`), que costumam já estar instalados. O ffmpeg vem pelo pip se não houver outro.
4. **Escreva um arquivo novo**, como `../viagens.json`, no formato do `voos.json`. Os campos estão no `README.md`, em "Suas viagens". Preencha `nomes` com o nome de cada cidade no idioma da pessoa (a lista de aeroportos está em inglês). Não altere o `voos.json` nem publique os dados da pessoa.
5. **Resolva os pontos turísticos.** Com as cidades definidas, ofereça sugestões em caixas de opções, com várias respostas: primeiro os que já existem no repositório, depois os famosos de cada cidade que você teria de modelar. Deixe a pessoa escrever outros. Veja a próxima seção.
6. **Gere a prévia:** `python gerar.py ../viagens.json --previa`. Abra o `previa.jpg` e confira siglas, cidades, companhias e a ordem. A primeira execução monta o globo e demora cerca de um minuto a mais.
7. **Gere o vídeo em segundo plano**, porque pode passar do limite de tempo de um comando:
   `nohup python gerar.py ../viagens.json -o ../retrospectiva.mp4 > ../log.txt 2>&1 &`
   Avise a pessoa da espera antes de começar: com 2 núcleos, conte uns 7 minutos para 40 segundos de vídeo. Acompanhe pelo `log.txt`: termina com "salvo em".
8. **Confira o vídeo:** extraia um quadro por trecho e um do final, e olhe as imagens. Só depois entregue o MP4 e conte o que você não conseguiu confirmar.

## Pontos turísticos

- O campo `pontos` liga uma cidade a um ou mais códigos: `"GIG": ["rio", "sao_januario"]`. O tamanho se ajusta à quantidade; até três por cidade fica bom. Com três ou mais, os primeiros da lista ficam atrás: ponha ali os mais altos. A lista de códigos está no `README.md`.
- Se a pessoa pedir um que não existe, escreva uma função em `src/pontos.py` com as formas da classe `Peca` e inclua no dicionário `PONTOS`. Use as funções que já estão lá como modelo.
- A base tem raio 1, o chão fica em z = 0,03 e a altura vai até cerca de 2,2. O lado de y negativo é a frente.
- Rode `python gerar.py --ponto codigo`, abra o `ponto.jpg` e ajuste até ficar reconhecível de todos os lados. Estátuas pedem atenção a braços e mãos.
- Estádios vão também no conjunto `ESTADIOS`, para serem vistos mais de cima.
- Não use logotipos nem escudos.

## Outros transportes

- `tipo`: `trem-bala`, `trem`, `carro`, `ônibus`, `navio`, `helicóptero` ou `balão`.
- Navio: a linha reta quase sempre passa por cima da terra. Informe em `via` alguns pontos no mar, como `[[lat, lon], ...]`, e confira na prévia.
- Trem, carro e ônibus: se o trajeto passar por cima da água, como em Rio-São Paulo, use `via` com alguns pontos em terra.
- Passeio de balão ou helicóptero: use a mesma cidade em `de` e `para`, e `km` se a pessoa souber. Use isso também em trajetos de menos de 40 km, que quase não apareceriam no mapa.

## O que mais dá para mudar

- Duração: `velocidade` (1.3 deixa mais curto, 0.8 mais longo). Cada cidade com ponto turístico soma cerca de 1,2 segundo. Como referência, 26 trechos com 6 dessas cidades dão 40 segundos.
- Companhia que não está em `companhias.json` (o gerador avisa, e o avião sai branco): informe as cores no campo `companhias` do arquivo de viagens.
- Cidade sem aeroporto: campo `lugares`, com latitude, longitude e país.
- Cor das rotas: `CORES`, em `src/desenho.py`.

## Se algo falhar

- **Não conseguiu clonar ou instalar pacotes:** o acesso à rede está desligado. Peça para a pessoa ativar "Allow network egress" nas configurações do Claude, em Capabilities, e tentar em uma conversa nova.
- **A conversa não executa código:** pode ser uma conversa anônima. Peça para a pessoa colar o prompt em uma conversa normal.
- **"Aeroporto não encontrado":** confira a sigla IATA ou use `lugares`.
- **Pouca memória:** diminua com `--processos 2`.

## Privacidade

Não mostre no vídeo código de reserva, número de fidelidade, hotel nem outros dados pessoais.
