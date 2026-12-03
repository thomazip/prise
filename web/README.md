# Prise Web

O Prise no navegador do iPhone (ou de qualquer aparelho da casa). A página é **a mesma do app**; o Mac roda um servidor pequeno que faz o trabalho com o yt-dlp e o ffmpeg e manda o arquivo pronto para o iPhone.

```mermaid
flowchart LR
    A[iPhone<br/>Safari] -- link --> B[server.py<br/>no Mac]
    B --> C[yt-dlp + ffmpeg]
    C --> D[~/Downloads/Prise]
    D -- arquivo --> A
```

O Mac precisa estar **ligado e acordado**, e o iPhone no **mesmo Wi-Fi** (ou com Tailscale, veja abaixo).

## Ligar (uma vez)

```bash
ln -sf ~/Projetos/prise/web/prise-web ~/.local/bin/prise-web
~/.local/bin/prise-web start
```

O `start` deixa o servidor rodando e faz ele iniciar sozinho sempre que você entra no Mac (um LaunchAgent em `~/Library/LaunchAgents/com.prise.web.plist`). Ele mostra o endereço com a chave, algo como:

```
http://MacBook-Air.local:8642/?k=<chave>
```

Na primeira vez, o macOS pode perguntar se o Python pode **aceitar conexões** (firewall) e **acessar a pasta Transferências**. Responda **Permitir** nos dois.

## No iPhone

1. Mande o endereço para o iPhone (AirDrop, Notas) e abra no **Safari**. A chave fica no endereço de propósito: o app da Tela de Início do iPhone tem armazenamento separado do Safari e abre exatamente o endereço com que foi adicionado.
2. Toque em **Compartilhar › Adicionar à Tela de Início**. O Prise vira um ícone, como um app.
3. Para usar: copie o link do post, abra o Prise, cole e toque em **Analisar**. Escolha MP4, MP3 ou GIF.
4. No fim:
   - **Baixar** salva em Arquivos › Transferências.
   - **Abrir** mostra o arquivo no Safari. Vídeo: toque em Compartilhar › **Salvar Vídeo** para ir às Fotos. GIF: toque e segure › **Adicionar às Fotos**.

**Baixados** guarda a lista neste aparelho, com Baixar e Abrir de novo enquanto o arquivo estiver na pasta do Mac.

## Comandos

| Comando | O que faz |
|---|---|
| `prise-web start` | Liga agora e no login |
| `prise-web stop` | Desliga e tira do login |
| `prise-web link` | Mostra o endereço com a chave (e o do Tailscale, se houver) |
| `prise-web status` | Diz se está rodando |
| `prise-web run` | Roda no Terminal, para testar (Ctrl+C para parar) |

Log: `~/Library/Logs/Prise/web.log`.

## Segurança

- Todo pedido à API precisa da **chave** (`~/Library/Application Support/Prise/web-key`, 144 bits aleatórios). Sem ela, a página abre vazia e pede a chave.
- O servidor **não executa comandos livres**: o navegador só escolhe formato, resolução, trecho e o link. O link precisa começar com `http(s)://`, vai depois de `--` e nada passa por shell.
- Só serve arquivos de dentro de `~/Downloads/Prise` (pedidos como `../../` são recusados).
- Para trocar a chave: apague o arquivo `web-key` e rode `prise-web start` de novo; abra o novo link no iPhone.
- É HTTP simples, sem cadeado. Dentro de casa ou pelo Tailscale (que já criptografa a conexão) isso é aceitável. **Não** abra a porta 8642 no roteador.

## Fora de casa

Instale o **[Tailscale](https://tailscale.com)** (gratuito para uso pessoal) no Mac e no iPhone, com a mesma conta. Depois `prise-web link` mostra também o endereço do Tailscale, que funciona de qualquer lugar enquanto o Mac estiver ligado.

## Ajustes

Variáveis de ambiente do servidor (edite o `.plist` ou rode com elas no `prise-web run`):

| Variável | Padrão |
|---|---|
| `PRISE_PORT` | `8642` |
| `PRISE_DEST` | `~/Downloads/Prise` |

Cookies do navegador e "Priorizar H.264" continuam nos **Ajustes** da página e valem para os pedidos feitos dela (os cookies são lidos do navegador **do Mac**).

## API

| Rota | O quê |
|---|---|
| `GET /` | A página do Prise (`../index.html`) com `window.PRISE_WEB=1` |
| `GET /api/tools` | Versões e caminhos de yt-dlp, ffmpeg, Homebrew; pasta de destino |
| `POST /api/analyze` `{url, cookies}` | Saída do `yt-dlp -J` |
| `POST /api/job` `{url, kind: v\|a\|g, val, pi, a, b, h264, cookies, title, id, label}` | Começa um download; devolve a tarefa |
| `GET /api/job?id=` | Fase, %, velocidade, tempo restante, arquivo |
| `POST /api/cancel` `{id}` | Cancela |
| `GET /api/file?f=&k=[&dl=1]` | O arquivo (com suporte a `Range`, que o Safari exige para tocar vídeo) |
| `POST /api/update` | `brew upgrade yt-dlp` (ou `yt-dlp -U`) |

Os comandos do yt-dlp e do ffmpeg são os mesmos do app, descritos no [README principal](../README.md#comandos-exatos-que-o-app-executa).

## Remover

```bash
prise-web stop && rm ~/.local/bin/prise-web
```
