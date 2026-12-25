# No iPhone

O mesmo jogo do Android, num arquivo `.ipa` que se instala por fora da App Store. Serve
para iPhone com iOS 15 ou mais novo e uns 600 MB livres. Como nos outros, você traz o
`.bin` do seu disco americano (SLUS-01411).

**Estado em 25 de dezembro de 2026:** o `.ipa` existe, e o jogo foi jogado por toque no
simulador de iPhone da Apple, da escolha do disco ao fim do torneio, no iOS 18.6, no 26.5 e
no 27.2. Falta um iPhone de verdade, com o disco de verdade ([Testes](#testes)).

## Baixar

Entre no GitHub com a sua conta, abra
[a compilação da 1.2.0](https://github.com/dexmorgann/yfm-brasil/actions/runs/51699294480) e,
no fim da página, em *Artifacts*, clique em **ios**. Vem um `.zip`, com o
`yfm-brasil-v1.2.0-ios.ipa` dentro. O GitHub guarda esse arquivo até 24 de janeiro de 2027;
depois disso, [peça outra compilação](#como-é-feito).

## Antes de começar: os 7 dias

A Apple só deixa abrir um app de fora da loja se ele levar a assinatura de uma conta. O
programa que instala o `.ipa` assina com a sua:

| Conta Apple | Por quanto tempo o app abre |
| --- | --- |
| Grátis, a que você já tem | [7 dias](https://github.com/bryanthaboi/gen1recomp/blob/HEAD/docs/ios-install.md). Depois é renovar, e o save fica |
| Apple Developer, US$ 99 por ano | um ano |

Renovar é instalar de novo por cima, ou deixar que o programa renove sozinho. **Não apague
o app para renovar**: apagar leva junto o save e o disco. A conta grátis aceita até três apps
assim no mesmo iPhone, contando os vencidos.

## Instalar, a partir do Windows

Há dois caminhos. Os dois são programas de outras pessoas e pedem o seu Apple ID; se
preferir, crie um Apple ID só para isto.

### iloader, o mais curto

1. Instale o [iTunes](https://apple.co/ms) e o [iloader](https://github.com/nab138/iloader/releases):
   lá embaixo, em *Assets*, o arquivo que termina em `windows-x64.msi`. O endereço oficial
   dele é só esse e o iloader.app.
2. Ligue o iPhone no computador pelo cabo, desbloqueado, e toque em **Confiar**.
3. Abra o iloader. Ele fala português: em *Language*, escolha *Português (Brasileiro)*.
4. Entre com o Apple ID e com o código que chega no iPhone. Escolha o aparelho; se ele não
   aparecer, toque em **Atualizar dispositivos**.
5. **Importar IPA**, e escolha o `yfm-brasil-…-ios.ipa`.
6. No iPhone, faça as [duas permissões](#as-duas-permissões) abaixo.

Para renovar, repita os passos 2 a 5 antes de fechar os 7 dias, ou depois.

Se o iloader recusar o Apple ID com o erro **-29004**, não é a sua senha: aconteceu com
muita gente em dezembro de 2026. O que [resolveu para vários](https://github.com/nab138/iloader/issues/1600)
foi **Ajustes > Redefinir estado do Anisette**, fechar o iloader, abrir e entrar de novo.

O iloader também instala o [SideStore](https://github.com/SideStore/SideStore), uma loja que
fica no iPhone e renova os apps sem o computador. Ela precisa de outro app, o LocalDevVPN,
ligado nessa hora.

### AltStore, que renova pelo Wi-Fi de casa

1. Instale o [iTunes da loja da Microsoft](https://apps.microsoft.com/detail/9pb2mz1zmb1s) e
   o AltServer, como no [guia do AltStore](https://faq.altstore.io/altstore-classic/how-to-install-altstore-windows).
2. Com o iPhone no cabo, clique no ícone do AltServer, perto do relógio, e em **Install
   AltStore**.
3. Faça as [duas permissões](#as-duas-permissões).
4. Copie o `.ipa` para o iPhone, abra o AltStore, vá em **My Apps**, toque em **+** e escolha
   o arquivo.

O AltStore renova sozinho quando o iPhone e o computador, com o AltServer aberto, estão no
mesmo Wi-Fi.

### As duas permissões

Só na primeira vez, com o jogo já instalado e
[nesta ordem](https://github.com/SideStore/SideStore-Docs/blob/main/docs/installation/install.mdx):

1. **Confiar na assinatura**: Ajustes > Geral > VPN e Gerenciamento de Dispositivo > o seu
   Apple ID > Confiar. O iPhone pode pedir para reiniciar.
2. **Modo de Desenvolvedor**: Ajustes > Privacidade e Segurança > Modo de Desenvolvedor.
   Ligue; o iPhone reinicia e pergunta de novo.

## O disco

Na primeira vez, o jogo pede a imagem do disco: toque em **Escolher imagem do disco...** e
aponte o `.bin` no app Arquivos. O jogo guarda uma cópia (uns 520 MB); a de fora pode ser
apagada.

O arquivo chega ao iPhone por qualquer um destes jeitos:

- **pelo cabo**, no iTunes: iPhone > Compartilhamento de Arquivos > YFM Brasil, e arraste o
  `.bin` para lá. O jogo acha sozinho, sem perguntar;
- pelo iCloud Drive, Google Drive ou OneDrive, e aí se escolhe no app Arquivos;
- copiando para Arquivos > No Meu iPhone > YFM Brasil.

## Jogar

- Os botões aparecem na tela no primeiro toque; **MENU** abre os menus. Um controle Bluetooth
  também serve.
- O jogo segue a chave de silencioso do iPhone. Sem som, olhe nela primeiro.
- Saves, replays e mods ficam em Arquivos > No Meu iPhone > YFM Brasil. **Arquivo > Exportar
  saves...** manda uma cópia para onde você quiser: vale a pena fazer isso às vezes.

### O que é diferente do Android

- Mudar o idioma, ligar ou desligar mods e importar saves pedem que o jogo comece de novo, e
  o iPhone não deixa um app fazer isso. Ele avisa, fecha, e você abre outra vez.
- **Mods de outras pessoas com código próprio não funcionam**: o iPhone só roda código que
  veio dentro do app. Os que vêm com o jogo estão dentro dele. Mods só com dados, como os
  que o FM Editor faz, funcionam.
- O jogo não avisa quando sai versão nova. Quem usa AltStore ou SideStore pode pôr como fonte
  o arquivo `altstore.json` de uma versão publicada, e a loja avisa.

## Se algo der errado

| O que acontece | O que fazer |
| --- | --- |
| O ícone aparece, mas o jogo não abre | Faça as [duas permissões](#as-duas-permissões). Se já abriu antes, os 7 dias passaram: renove |
| "Esta ROM não serve" | O arquivo não é o `.bin` do disco americano |
| O jogo fechou sozinho | Em Arquivos > No Meu iPhone > YFM Brasil, o `log.txt` tem o que aconteceu; se você já abriu o jogo de novo, é o `log-before.txt` |
| A tela fica preta | No mesmo lugar, crie um `environment.txt` com a linha `MEMORIES_GLES=0`: o jogo desenha de outro jeito |
| O jogo fica em inglês depois de um replay | Feche e abra o jogo. Acontece na 1.2.0, no computador também, com quem nunca mexeu em nenhuma opção; mude uma, qualquer que seja, e não volta |

## Como é feito

O jogo do iPhone é o do Android e o do Mac: o código traduzido para arm64
([ARM64](macos-arm64.md)), sem nada gerado na hora, porque o iOS não deixa. O que é só dele:

| Parte | Onde |
| --- | --- |
| O disco, os arquivos, o recomeço, as pastas | `src/pc/platform/ios.c` |
| As telas do sistema: escolher arquivo, compartilhar | `src/pc/platform/ios_ui.m` |
| Os mods com código, ligados dentro do programa | `tools/pc/build_ios_mods.py`, `src/pc/mods/built_in_mods.h` |
| O pacote, os ícones e a fonte do AltStore | `tools/pc/package_ios.py` |

Só um Mac com o Xcode compila:

```sh
python3 tools/pc/build_arm64.py --target ios
python3 tools/pc/package_ios.py                      # tmp/pc-release/ios/yfm-brasil-….ipa
```

O `.ipa` da 1.2.0 foi feito com o Xcode 16.4, como o do simulador, que abre também no iOS 27.
Com o Xcode 27, use um SDL mais novo que o 3.4.16: este não descobre
[para que lado a tela está](https://github.com/libsdl-org/SDL/commit/114aca1727c755104ecfbd3bf4db986e0ff483e2)
nos aplicativos feitos com ele.

Sem Mac, o GitHub empresta um: em **Actions > iPhone > Run workflow**
([`ios.yml`](../.github/workflows/ios.yml)). O `.ipa` fica no fim da página, em *Artifacts*.
Às vezes não sobra Mac, e o GitHub desiste depois de 15 minutos: rode de novo.

O desenho sai por OpenGL ES, que a Apple considera antigo. Onde ele não existir, o jogo usa
o desenhista do SDL, que fala Metal; `MEMORIES_GLES=0` força esse caminho.

## Testes

- `tools/pc/test_ios_system.py`: a parte do sistema (`ios.c`) com telas de mentira, em
  qualquer Linux.
- `tools/pc/test_package_ios.py`: o conteúdo do pacote.
- `tools/pc/test_ios_simulator.py`: num Mac, abre o jogo no simulador e joga por toque. Escolhe
  o disco no app Arquivos, mexe no launcher e nos menus, aperta cada botão da tela, sai para a
  tela de início e volta, gira o aparelho, liga mods, grava e compartilha um replay, salva e
  carrega, instala o jogo por cima dele mesmo, e compara o que aparece na tela com o que o jogo
  desenhou, por OpenGL ES e por Metal. No fim, o torneio inteiro e um duelo com o que as
  cartas novas fazem.

No simulador de um iPhone 16 Pro, em 25 de dezembro de 2026, com o disco de mentira:

| O quê | iOS 18.6 | iOS 26.5 | iOS 27.2 |
| --- | --- | --- | --- |
| Primeira abertura: um arquivo errado, e o disco escolhido no app Arquivos | passa | passa | passa |
| Launcher, cada botão da tela, dois dedos juntos, girar | passa | passa | passa |
| Menus; um replay gravado, compartilhado e assistido depois de reabrir, igual quadro a quadro | passa | passa | passa |
| Sair para a tela de início e voltar | passa | passa | passa |
| Mudar o idioma, desligar um mod e abrir de novo | passa | passa | passa |
| Instalar por cima, como na renovação dos 7 dias: arquivos, opções e disco ficam | passa | passa | passa |
| A tela igual ao que o jogo desenhou, por OpenGL ES e por Metal | passa | passa | passa |
| Estados salvos, e cada mod com código | passa | passa | passa |
| Salvar e continuar, perder um duelo, o torneio inteiro, o que as cartas novas fazem | passa | passa | passa |

**Falta um iPhone de verdade.** Só ele diz se o jogo mantém a velocidade, se esquenta, como o
som sai e como a tela responde ao dedo. As figuras, a música e a abertura também: o disco de
mentira não tem nenhuma.
