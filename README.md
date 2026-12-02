# KOF XV — Guia de treino

Guia de fãs em português para os 61 lutadores de The King of Fighters XV. Escolha seu personagem para consultar combos, comandos e frame data.

- [Abrir o guia no GitHub Pages](https://gamosidev.github.io/kof-xv-guia/)
- Para usar offline, abra o `index.html` no navegador. Retratos, tabelas e combos ficam no próprio arquivo. Vídeos e links de fontes precisam de internet.

Em **Biblioteca**, use **Fonte das rotas** para alternar entre as capturas do Dream Cancel e a biblioteca anterior. Os filtros de barras e posição usam os campos da fonte. Abra **Como executar** para ler os passos quando os separadores da sequência permitem uma leitura direta.

Em **Frame data**, use **Fonte da tabela** para comparar o Dream Cancel com o ROBKOF e as correções da SNK. A página indica a data de edição da wiki. Essa data descreve a página e não certifica a versão de cada valor ou combo. As notas técnicas importadas mantêm o inglês da wiki.

## Atualizar as capturas

Com Python 3.10 ou superior, execute o comando abaixo na pasta do repositório. O script usa os arquivos `.htm` e `.html` da wiki salva, extrai dados e atualiza a seção incorporada no `index.html`. Guarde as capturas fora do repositório.

```powershell
python scripts/import_dream_cancel.py "../DREAM CANCEL - PAGINA SALVA"
```

## Fontes

- [Dream Cancel Wiki](https://www.dreamcancel.com/wiki/The_King_of_Fighters_XV)
- [ROBKOF Frame Data](https://robkof.com/kof15-frame-data/)
- [Manual da SNK](https://www.snk-corp.co.jp/webmanual/kofxv/en/howtoplay2.php)
- [Atualizações oficiais da SNK](https://www.snk-corp.co.jp/us/games/kof-xv/)

The King of Fighters XV e os retratos dos personagens são da SNK.
