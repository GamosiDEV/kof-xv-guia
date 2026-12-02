# KOF XV — Guia de treino

Guia de fãs em português brasileiro para os 61 lutadores de The King of Fighters XV. Escolha seu personagem para consultar combos, comandos e dados de frames.

- [Abrir o guia no GitHub Pages](https://gamosidev.github.io/kof-xv-guia/)
- Para usar offline, abra o `index.html` no navegador. Retratos, tabelas e combos ficam no próprio arquivo. Vídeos e links de fontes precisam de internet.

Em **Combos**, busque pelo comando, filtre por barras e posição, e abra **Como executar**. Quando a fonte registra mais de um início, selecione a opção no próprio cartão.

Em **Dados de frames**, os valores complementares aparecem na mesma tabela. Abra as fontes na linha de um golpe para conferir valores divergentes e datas de edição. O asterisco marca uma correção com fonte oficial.

## Atualizar as capturas

Com Python 3.10 ou superior, execute o comando abaixo na pasta do repositório. O script usa os arquivos `.htm` e `.html` da wiki salva, extrai dados e atualiza a seção incorporada no `index.html`. Guarde as capturas fora do repositório.

```powershell
python scripts/import_dream_cancel.py "../DREAM CANCEL - PAGINA SALVA"
```

Para atualizar os textos em português, instale `ctranslate2` e `sentencepiece` em um ambiente Python e extraia o pacote [Argos en–pt 1.9](https://argos-net.com/v1/translate-en_pt-1_9.argosmodel) como um ZIP. Execute o comando abaixo com o diretório extraído. O cache reaproveita traduções entre atualizações. O guia incorpora os textos e abre sem o modelo.

```powershell
python scripts/localize_guide.py "CAMINHO_DO_MODELO" --cache "../kof-traducao-cache.json"
```

## Fontes

- [Dream Cancel Wiki](https://www.dreamcancel.com/wiki/The_King_of_Fighters_XV)
- [ROBKOF Frame Data](https://robkof.com/kof15-frame-data/)
- [Manual da SNK](https://www.snk-corp.co.jp/webmanual/kofxv/en/howtoplay2.php)
- [Atualizações oficiais da SNK](https://www.snk-corp.co.jp/us/games/kof-xv/)

The King of Fighters XV e os retratos dos personagens são da SNK.
