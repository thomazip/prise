# Prise no iPhone

O iPhone não roda o yt-dlp nem o ffmpeg, e o app do Prise só existe no Mac. A solução usa o **Mac como motor**: um Atalho no iPhone manda o link para o Mac por SSH, o Mac baixa e salva em **iCloud Drive › Prise**, e o arquivo aparece no app Arquivos do iPhone (e, se você quiser, nas Fotos).

Continua tudo grátis, local e sem servidor de terceiros: o link vai do iPhone direto para o seu Mac.

```mermaid
flowchart LR
    A[Post no iPhone<br/>Compartilhar › Prise] --> B[Atalho<br/>escolhe Vídeo, MP3 ou GIF]
    B -- SSH --> C[prise-get<br/>no Mac]
    C --> D[yt-dlp + ffmpeg]
    D --> E[iCloud Drive/Prise]
    E --> F[Arquivos ou Fotos<br/>no iPhone]
```

## O que precisa

- O Mac **ligado e acordado** (tampa aberta, ou ligado na tomada com "Despertar para acesso à rede" ativado em Ajustes do Sistema › Bateria › Opções).
- iPhone e Mac **na mesma rede Wi-Fi**. Para usar fora de casa, veja [Fora de casa](#fora-de-casa).
- yt-dlp e ffmpeg instalados no Mac (o app Prise já instala).
- iCloud Drive ligado no Mac e no iPhone.

## 1. No Mac: instalar o script

O script `prise-get` fica nesta pasta. Crie um atalho para ele em `~/.local/bin`:

```bash
mkdir -p ~/.local/bin && ln -sf ~/Projetos/prise/iphone/prise-get ~/.local/bin/prise-get
```

Teste no Terminal (o link vai em base64, como o Atalho manda):

```bash
~/.local/bin/prise-get mp3 "$(printf 'https://www.youtube.com/watch?v=jNQXAC9IVRw' | base64)"
```

A última linha deve ser `OK|Me at the zoo [jNQXAC9IVRw] audio.mp3`, e o arquivo aparece em iCloud Drive › Prise.

## 2. No Mac: ligar o Início de Sessão Remoto (SSH)

1. **Ajustes do Sistema › Geral › Compartilhamento**.
2. Ligue **Início de Sessão Remoto**.
3. Clique no **(i)** ao lado e, em "Permitir acesso para", escolha **Apenas estes usuários** com só o seu usuário.
4. Anote o endereço que aparece ali, algo como `ssh <seu-usuário>@<nome-do-mac>.local`.

Se o Atalho responder "Sem permissão para gravar no iCloud Drive", volte nesse **(i)** e ligue **Permitir acesso total ao disco para usuários remotos**.

## 3. No iPhone: montar o Atalho

Abra o app **Atalhos**, toque em **+** e dê o nome **Prise**. Adicione as ações nesta ordem:

1. Toque no **(i)** do atalho (embaixo) e ligue **Mostrar na Planilha de Compartilhamento**. Em tipos aceitos, deixe só **URLs** e **Texto**. Em "Se não houver entrada", escolha **Obter Área de Transferência**. Assim funciona tanto pelo Compartilhar quanto com o link copiado.
2. **Codificar em Base64** (*Base64 Encode*), com a **Entrada do Atalho**. Toque na seta da ação e deixe **Quebras de Linha: Nenhuma**.
3. **Escolher do Menu** (*Choose from Menu*), pergunta "Baixar como", com três opções:
   - **Vídeo**: ação **Texto** com `video`
   - **MP3**: ação **Texto** com `mp3`
   - **GIF**: ação **Pedir Entrada** (Texto, pergunta "Início", padrão `0:00`), depois **Definir Variável** `inicio`; **Pedir Entrada** ("Fim", padrão `0:10`), depois **Definir Variável** `fim`; por último a ação **Texto** com `gif`, espaço, a variável `inicio`, espaço, a variável `fim`.
4. Depois do **Fim do Menu**: **Definir Variável** `modo` com o **Resultado do Menu**.
5. **Executar Script via SSH** (*Run Script over SSH*):
   - Host: `<nome-do-mac>.local` · Porta: `22` · Usuário: `<seu-usuário>`
   - Autenticação: **Chave SSH** (veja o passo 4 abaixo)
   - Script (digite o texto e insira as variáveis onde indicado):
     ```
     ~/.local/bin/prise-get [modo] '[Texto Codificado em Base64]'
     ```
6. **Dividir Texto** com o **Resultado do Shell Script**, separador **Personalizado** `|`.
7. **Se** (*If*) o **Primeiro Item** de **Texto Dividido** **é** `OK`:
   - **Mostrar Notificação**: "Salvo em iCloud Drive/Prise: " + **Último Item** de Texto Dividido.
   - **Opcional, para ir para as Fotos** (só vídeo e GIF): **Esperar** 5 segundos; **Obter Arquivo da Pasta** (*Get File from Folder*), pasta **iCloud Drive › Prise**, caminho = **Último Item**; **Salvar no Álbum de Fotos**. Se o iCloud ainda não tiver sincronizado, essa parte falha, mas o arquivo continua no app Arquivos.
   - **Senão**: **Mostrar Alerta** com o **Último Item** (é a mensagem de erro).

O link vai em base64 de propósito: um link com aspas ou `;` não consegue virar comando no Mac.

## 4. Chave SSH (uma vez só)

1. Na ação **Executar Script via SSH**, em Autenticação, escolha **Chave SSH**. O Atalhos cria uma chave para o iPhone.
2. Toque em **Chave SSH › Compartilhar Chave Pública** e mande para o Mac (AirDrop, Notas ou Mensagens).
3. No Mac, cole a linha inteira (começa com `ssh-ed25519` ou `ssh-rsa`) no fim deste arquivo:
   ```bash
   mkdir -p ~/.ssh && chmod 700 ~/.ssh && nano ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys
   ```

A chave pública não é segredo; a privada fica guardada no iPhone. Não use senha no Atalho: ela ficaria gravada no Atalho em texto.

## Uso

- No TikTok, Instagram, X, YouTube… toque em **Compartilhar › Prise**, escolha Vídeo, MP3 ou GIF.
- Ou copie o link e rode o Atalho **Prise** (pela tela de Início, widget ou Siri: "Prise").
- Os arquivos ficam em **Arquivos › iCloud Drive › Prise**.

| Formato | O que o Mac faz |
|---|---|
| Vídeo | MP4 até 1080p, priorizando H.264 + AAC (abre em qualquer app do iPhone) |
| MP3 | Áudio a 192 kbps |
| GIF | Trecho escolhido, 480 px no lado maior, 15 fps, até 60 s |

## Fora de casa

Instale o **[Tailscale](https://tailscale.com)** (plano pessoal gratuito, cliente open source) no Mac e no iPhone, com a mesma conta. No Atalho, troque o host `<nome-do-mac>.local` pelo nome do Mac no Tailscale (aparece no app, algo como `macbook-air`). O resto não muda. O Mac continua precisando estar ligado e acordado.

## Problemas comuns

| Mensagem | O que fazer |
|---|---|
| "Não foi possível conectar" / tempo esgotado | Mac dormindo, outra rede ou Início de Sessão Remoto desligado. |
| "Permissão negada (publickey)" | A chave pública do iPhone não está em `~/.ssh/authorized_keys` do Mac. |
| `ERRO|Sem permissão para gravar no iCloud Drive` | Ligue "Permitir acesso total ao disco para usuários remotos" (passo 2). |
| `ERRO|Esse post pede login` | Baixe pelo app Prise no Mac, com os cookies do navegador. |
| `ERRO|O site mudou algo` | No Mac: `brew upgrade yt-dlp`. |
| O arquivo não aparece nas Fotos | O iCloud demorou para sincronizar. Ele está em Arquivos › iCloud Drive › Prise; aumente a espera para 10 s se acontecer sempre. |

O log da última execução fica em `~/Library/Caches/Prise/iphone/last.log` no Mac.

## Remover

1. Apague o Atalho no iPhone.
2. No Mac: `rm ~/.local/bin/prise-get`, desligue o Início de Sessão Remoto e tire a linha da chave de `~/.ssh/authorized_keys`.
