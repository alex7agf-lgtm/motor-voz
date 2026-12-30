# motor-voz

Clonagem de voz grátis no GitHub Actions (só CPU), dividida em até 20 máquinas ao mesmo tempo.
Motor: [Chatterbox Multilingual](https://github.com/resemble-ai/chatterbox) (Resemble AI, licença MIT), português incluído.
Todo áudio gerado pelo Chatterbox leva a marca d'água inaudível Perth, da Resemble AI.

## Privacidade

Este repositório tem **só o programa**. Gravações de referência, textos e áudios gerados
**nunca** entram aqui: entram e saem pelo Google Drive do dono, com `rclone` e secrets do repositório.
O workflow só roda manualmente (`workflow_dispatch`) e só para o dono; não gera artifacts e não
imprime texto no log.

Secrets necessários: `RCLONE_GDRIVE_CONF` (conteúdo do rclone.conf) e `RCLONE_GDRIVE_DEST`
(ex.: `gdrive:MinhaPasta`).

## Como usar

1. No Drive, crie `<DEST>/motor-voz/pedidos/<nome>/` com:
   - `pedido.json` (exemplo em `exemplos/pedido.json`);
   - a referência (`ref.wav`, 10 a 20 s de fala limpa) e o texto (`.txt` ou `.json`).
2. Actions → "Clonar voz" → Run workflow → nome do pedido.
3. Resultado em `<DEST>/motor-voz/saidas/<nome>/` (ou em `pasta_drive`, relativa a `<DEST>`):
   um WAV 48 kHz mono a -14 LUFS por arquivo, MP3 em `ouvir/` e `relatorio.json`.

### pedido.json

| campo | o que faz |
|---|---|
| `texto` | `texto.txt` (um parágrafo por linha) ou `texto.json` (`{"blocos": [{"arquivo": "X.wav", "texto": "...", "referencia": "opcional.wav"}]}`) |
| `referencia` | WAV de referência padrão |
| `partes` | máquinas ao mesmo tempo (1 a 20) |
| `tom_semitons` | altura da voz (negativo = mais grave) |
| `timbre_semitons` | "corpo" da voz sem mudar altura nem ritmo (−2 a +2 já muda bem) |
| `pasta_drive` | onde entregar, relativo a `<DEST>` |
| `pular_arquivos` | arquivos do .json que não precisam ser gerados |
| `ajuste` | opcional: `{"exaggeration": 0.5, "cfg_weight": 0.5, "temperature": 0.8}`; sem ele vale 0,35 / 0,3 / 0,75 |

Velocidade medida: ~13 s de CPU por segundo de voz em cada máquina de 2 núcleos.
Com 20 máquinas, 45 min de narração saem em cerca de 40 min.

## Uso responsável

Use só vozes que você pode usar: a sua, de pessoas que autorizaram, ou saídas de TTS cujos
termos permitem o uso. Não clone voz de terceiros sem consentimento.
