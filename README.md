# Prise

> *Prise* (francês): "tomada", como em *prise de vue*, a filmagem. Também quer dizer "captura".

App pessoal de Mac para baixar vídeos e áudios de posts de qualquer rede social. Você cola o link e o Prise mostra **só as resoluções que aquele vídeo realmente tem**. Um clique baixa em MP4, extrai o áudio em MP3 ou corta um trecho em GIF.

- **Vídeo MP4**: 4K, 2K, 1080p, 720p, 480p, 360p… com tamanho estimado e codec (H.264, VP9, AV1, HEVC)
- **Áudio MP3**: 320, 192 ou 128 kbps
- **GIF**: escolha um trecho (até 60 s) e gere um GIF em loop de 640, 480 ou 320 px
- Funciona com YouTube, X/Twitter, Instagram, TikTok, Facebook, Reddit, Vimeo, Threads, Bluesky, Kwai, Pinterest, Twitch e [mais de mil sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)

**No iPhone:** abra o **Prise Web** no Safari: a mesma tela, servida pelo seu Mac, que faz o download e manda o arquivo para o iPhone. Veja [web/README.md](web/README.md). Há também um caminho por Atalho, em [iphone/README.md](iphone/README.md).

Feito para uso pessoal (memes, principalmente). Custo zero, sem servidor, tudo open source e **tudo roda no seu Mac**: nenhum link ou arquivo passa por serviço de terceiros.

---

## Como funciona

O Prise é um único `index.html` (HTML, CSS e JavaScript, sem dependências) publicado como **Artifact do Claude** com a capacidade `desktop`. No Claude para Mac ele vira um app de verdade, com janela, ícone no Dock e menu. O trabalho pesado fica com duas ferramentas livres que rodam localmente:

- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** lê o post, lista os formatos e baixa.
- **[ffmpeg](https://ffmpeg.org)** junta vídeo e áudio num MP4, converte áudio para MP3 e gera os GIFs.

```mermaid
flowchart LR
    A[Você cola o link<br/>⌘V, arrastar ou campo] --> B[Prise<br/>index.html no app do Claude]
    B -- "yt-dlp -J" --> C[yt-dlp<br/>no seu Mac]
    C -- JSON com formatos --> B
    B --> D[Tira de filme<br/>MP4 por resolução + MP3 + GIF]
    D -- clique --> E[yt-dlp baixa]
    E --> F[ffmpeg junta / converte]
    F --> G[~/Downloads/Prise]
    C <-. internet .-> H[Site do post]
```

O app chama os programas direto (`childProcess.spawn`, **sem shell**). O link vai como argumento depois de `--`, então não há como um link malicioso virar comando.

## Instalação passo a passo

1. **Instale o Claude para Mac** (se ainda não tem) e entre na sua conta.
2. **Abra o Artifact do Prise** no Claude e clique em **Instalar como app** (o botão aparece na própria página ou no menu do artifact). O Prise ganha ícone no Dock e na pasta de apps.
3. **Abra o Prise** e clique em **Permitir acesso**. O Claude vai avisar que o app pode rodar programas e mexer em arquivos; isso é necessário para rodar o yt-dlp e salvar os vídeos.
4. **Preparar o Mac**: o app procura `yt-dlp`, `ffmpeg` e `brew` em `/opt/homebrew/bin`, `/usr/local/bin`, `~/.local/bin` e `/usr/bin`.
   - **Sem Homebrew**: o app mostra o comando oficial de instalação com um botão **Copiar**. Cole no Terminal:
     ```bash
     /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
     ```
   - **Com Homebrew**: clique em **Instalar yt-dlp e ffmpeg** e acompanhe o log. Se preferir o Terminal:
     ```bash
     brew install yt-dlp ffmpeg
     ```
5. Clique em **Verificar de novo**. Pronto.

> Por que o app procura em pastas fixas? Apps gráficos do macOS não herdam o `PATH` do seu Terminal, então o Prise passa um `PATH` próprio para os processos.

## Uso

1. Copie o link de um post.
2. Na janela do Prise, aperte **⌘V** em qualquer lugar: ele cola e já analisa. Também dá para arrastar o link para a janela ou usar o campo e o botão **Analisar**.
3. Aparece o cartão do vídeo (miniatura, rede, título, autor, visualizações e duração) e **a carta** de opções, em três grupos:
   - em **Vídeo MP4**, cada cartão é uma resolução, com tamanho e codec. Os marcados **Sem H.264** podem não abrir no QuickTime ou no WhatsApp.
   - em **Áudio MP3**, as três qualidades.
   - a faixa **GIF** tem o **trecho** (de / até, em minutos:segundos, como `0:05`) e três tamanhos. O tamanho estimado muda conforme o trecho.
4. Um clique baixa. A barra mostra a fase (baixando vídeo, baixando áudio, juntando, convertendo, gerando GIF), %, velocidade e tempo restante, com **Cancelar**.
5. No fim: **Abrir** ou **Mostrar no Finder**. Se a janela estiver em segundo plano, chega uma notificação "Pronto".

Posts com vários vídeos (X, Instagram) mostram os botões **Vídeo 1, Vídeo 2…** para escolher qual baixar.

**Baixados** guarda os últimos 40 arquivos, com Finder e Abrir; avisa se o arquivo foi movido ou apagado. **Limpar lista** só apaga a lista, nunca os arquivos.

Atalhos: **⌘L** foca o campo de link, **⇧⌘B** abre Baixados, **⇧⌘A** abre Ajustes, **Esc** fecha painéis.

## Ajustes

| Ajuste | Padrão | O que faz |
|---|---|---|
| Pasta de destino | `~/Downloads/Prise` | Onde os arquivos são salvos. Aceita `~`. |
| Cookies do navegador | Não usar | Chrome, Safari, Firefox, Brave, Edge ou Arc. Para posts privados ou com restrição de idade: o yt-dlp usa o login que você já tem no navegador. |
| Priorizar H.264 + AAC | Ligado | Prefere o codec que abre em qualquer lugar (QuickTime, WhatsApp, iPhone). Desligado, pega o melhor codec disponível (VP9/AV1). |
| Ferramentas | — | Versões e caminhos de yt-dlp, ffmpeg e Homebrew; **Atualizar yt-dlp** com log. |

## Comandos exatos que o app executa

Análise:
```bash
yt-dlp -J --no-warnings --ignore-config --no-playlist [--cookies-from-browser <nav>] -- <link>
```

Argumentos comuns de download:
```bash
--ignore-config --newline --progress --no-simulate --no-mtime --no-colors --no-playlist
--ffmpeg-location <ffmpeg> -P <pasta destino>
--progress-template "download:PROG|%(progress.downloaded_bytes)s|%(progress.total_bytes)s|%(progress.total_bytes_estimate)s|%(progress.speed)s|%(progress.eta)s"
--progress-template "postprocess:POST|%(progress.postprocessor)s"
--print "after_move:FILE|%(filepath)s"
[--cookies-from-browser <nav>] [--playlist-items <n>]
```

Vídeo MP4 até a altura `H`:
```bash
-o "%(title).90B [%(id)s] %(height&{}p|video)s.%(ext)s"
-f "bv*[height<=H]+ba/b[height<=H]/b" --merge-output-format mp4
-S "res,vcodec:h264,acodec:aac"        # só com "Priorizar H.264" ligado
-- <link>
```

Áudio MP3:
```bash
-o "%(title).90B [%(id)s] audio.%(ext)s"
-f "ba/b" -x --audio-format mp3 --audio-quality <kbps>K
-- <link>
```

GIF (duas etapas). Primeiro uma cópia só de vídeo, pequena, vai para o cache; ela é reaproveitada se você gerar outro GIF do mesmo post:
```bash
yt-dlp <argumentos comuns sem postprocess> --force-overwrites -P ~/Library/Caches/Prise \
  -o "gif-source.%(ext)s" -f "bv*/b" -S "res:720" -- <link>      # res:480 para o GIF de 320 px
```
Depois o ffmpeg corta o trecho e gera o GIF com paleta própria (cores muito melhores que a paleta padrão):
```bash
ffmpeg -hide_banner -nostdin -y -ss <início> -t <duração> -i <cópia> \
  -vf "fps=15,scale='if(gte(iw,ih),480,-1)':'if(gte(iw,ih),-1,480)':flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=256:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" \
  -loop 0 "<pasta destino>/<título> [<id>] gif 480px 0-8s.gif"
```
| Opção | Lado maior | Quadros por segundo |
|---|---|---|
| 640 px | 640 | 15 |
| 480 px | 480 | 15 |
| 320 px | 320 | 12 |

O tamanho vale para o **lado maior**, então um vídeo vertical também sai com 480 px de altura no GIF de 480. O nome inclui o trecho, então GIFs de trechos diferentes não se sobrescrevem.

> **Por que nomes diferentes para MP4 e MP3?** Se os dois usassem o mesmo nome, ao extrair o MP3 o yt-dlp apagaria o MP4 (acontece em sites que só têm formato combinado). Com `… 720p.mp4` e `… audio.mp3` os dois convivem. Testado em 2026-12-02 com um vídeo do YouTube: os dois arquivos ficaram na pasta.

Outros comandos:

| Quando | Comando |
|---|---|
| Miniatura | `/usr/bin/curl -sSL --max-time 12 -o ~/Library/Caches/Prise/thumb -- <url da miniatura>` |
| Instalar ferramentas | `brew install yt-dlp ffmpeg` |
| Atualizar yt-dlp | `brew upgrade yt-dlp` (ou `yt-dlp -U` se não veio do Homebrew) |
| Versões | `yt-dlp --version`, `ffmpeg -hide_banner -version`, `brew --version` |

Os processos recebem um ambiente explícito: `PATH` com as pastas acima mais `/bin:/usr/sbin:/sbin`, `HOME`, `USER`, `LANG=LC_ALL=en_US.UTF-8`.

### Como o tamanho e o rótulo são calculados

- **Rótulo pela menor dimensão**: um vídeo vertical 1080×1920 aparece como **1080p**, não 4K. A partir de 2160 vira **4K**, de 1440 vira **2K**.
- **Tamanho** = `filesize` (ou `filesize_approx`) do melhor vídeo naquela altura + o do melhor áudio.
- **MP3** ≈ duração × kbps × 125 bytes.
- **GIF** ≈ largura × altura × fps × segundos × 0,3 bytes. O fator 0,3 foi medido em 2026-12-03 num trecho de 8 s do YouTube (640 px: 8,2 MB; 480 px: 5,0 MB; 320 px: 2,1 MB). Cenas paradas ficam menores, cenas com muito movimento, maiores.
- Se o site não informa resoluções, aparece uma única opção **Melhor**.

## Arquivos que o app cria

| Caminho | O quê |
|---|---|
| `~/Downloads/Prise/` (ou a pasta escolhida) | Os vídeos e áudios baixados |
| `~/Library/Application Support/Prise/state.json` | Ajustes e histórico (últimos 40) |
| `~/Library/Caches/Prise/thumb` | A última miniatura (sobrescrita a cada análise) |
| `~/Library/Caches/Prise/gif-source.*` | Cópia só de vídeo usada para gerar GIFs (substituída ao trocar de post) |

## Desinstalação

1. Remova o app: arraste o Prise da pasta de apps para o Lixo (ou desinstale pelo Claude).
2. Apague os dados do app:
   ```bash
   rm -rf ~/Library/Application\ Support/Prise ~/Library/Caches/Prise
   ```
3. Se quiser remover também as ferramentas:
   ```bash
   brew uninstall yt-dlp ffmpeg
   ```
4. Os vídeos, áudios e GIFs baixados continuam em `~/Downloads/Prise` até você apagar.

## Problemas comuns

| Mensagem | O que fazer |
|---|---|
| **Link não suportado** | O site não é reconhecido pelo yt-dlp, ou o link não aponta para o post. Abra o post e copie o link dele. |
| **Não achei vídeo nesse post** | O post é só imagem/texto. Em carrossel, tente outro item. |
| **Esse post pede login** | Em Ajustes, escolha o navegador em que você está logado em **Cookies do navegador**. |
| **Não deu para ler os cookies** | O Safari exige **Acesso Total ao Disco** para o Claude (Ajustes do Sistema › Privacidade e Segurança). Em outros navegadores, feche o navegador e tente de novo. |
| **O site mudou alguma coisa** (HTTP 403, 429, `nsig`) | Clique em **Atualizar yt-dlp**. Os sites mudam com frequência e o yt-dlp acompanha. |
| **Sem conexão com o site** | Confira a internet. |
| Vídeo não abre no QuickTime/WhatsApp | Ligue **Priorizar H.264 + AAC** e baixe uma resolução sem o selo **Sem H.264**. |
| **Trecho inválido** | Use minutos:segundos (`0:05`) ou só segundos (`5`). O fim precisa vir depois do início e o trecho pode ter até 60 s. |
| GIF muito pesado | Encurte o trecho ou use 320 px. GIF não comprime como vídeo: 10 s em 640 px passam fácil de 10 MB. |
| Botão de instalar não aparece | Abra o artifact no **Claude para Mac**; no navegador o Prise só mostra uma prévia com dados de exemplo. |

Todo erro tem **Detalhes técnicos** com o fim da saída do yt-dlp.

## Estrutura do código

Tudo está em `index.html`, de cima para baixo:

| Parte | O que faz |
|---|---|
| `<script id="claude-artifacts-manifest">` | Declara as permissões `full-access` e `notifications` |
| `<style>` | Identidade visual: papel frio, tinta e um acento bordô; *Instrument Serif* nos números e títulos, em itálico só no nome, *Instrument Sans* no resto. Tema claro e escuro via `light-dark()`. |
| `options()` | Transforma o JSON do yt-dlp nas opções de MP4/MP3 (rótulo, tamanho, codec, aviso de H.264) |
| `renderClip()`, `renderReel()` | Cartão do vídeo e a carta de opções |
| `run()` | Roda um programa sem shell, lendo stdout/stderr linha a linha |
| `findTools()`, `gate()`, `brewInstall()` | Detecção de ferramentas, permissão e assistente de preparação |
| `analyze()`, `loadThumb()` | Análise do link e miniatura (via `curl`, porque o Artifact bloqueia imagens remotas) |
| `download()` | Monta os argumentos, lê `PROG|`, `POST|` e `FILE|`, salva no histórico, notifica |
| `trimRange()`, `renderGifs()`, `makeGif()` | Trecho do GIF, estimativa de tamanho e as duas etapas (yt-dlp + ffmpeg) |
| `explain()` | Traduz erros do yt-dlp em mensagens claras |
| `demoAnalyze()`, `demoDownload()` | Prévia com dados de exemplo fora do app instalado |
| `drawIcon()` | Desenha o ícone do Dock num canvas 256×256 |
| bloco final | Instala/abre fora do app; dentro dele: ícone, janela (`hiddenInset`), menu (o `editMenu` faz o ⌘V funcionar) e permissão |

## Licenças

- **Prise**: [MIT](LICENSE).
- **yt-dlp**: [The Unlicense](https://github.com/yt-dlp/yt-dlp/blob/master/LICENSE) (domínio público).
- **ffmpeg**: [LGPL 2.1+ / GPL 2+](https://ffmpeg.org/legal.html), conforme a compilação (a do Homebrew inclui componentes GPL).
- **Homebrew**: [BSD 2-Clause](https://github.com/Homebrew/brew/blob/master/LICENSE.txt).
- Fontes **Instrument Serif** e **Instrument Sans**: [SIL Open Font License](https://openfontlicense.org), via Google Fonts.

Baixe só o que você tem direito de baixar e respeite os termos de cada site.
