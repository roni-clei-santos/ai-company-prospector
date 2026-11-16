---
name: build-company-list
description: Monta a planilha de empresas (empresas-<tecnologia>-<pais>.xlsx) para a prospecção, a partir de fontes públicas com evidência e link, e deixa o controle/progresso.json pronto para o /next-companies. Pesquisa só empresas que não estão nas planilhas anteriores e para por regras claras. Use quando o usuário digitar /build-company-list (opcional: limite N, que vale como a meta de empresas novas).
---

# /build-company-list — gerar a planilha real de empresas

Objetivo: montar, para qualquer pessoa, uma planilha de empresas que usam uma tecnologia num país ou região, com evidência e link de fonte em TODA linha. Nada inventado. O resultado alimenta o `/next-companies`.

Parâmetro opcional: `limite N` (ex.: `/build-company-list limite 5`). Ele vale como resposta da pergunta 7 (meta de N empresas novas).

Regra de ouro: empresa que já está numa planilha anterior, no `controle/progresso.json` ou numa coleta anterior NÃO é pesquisada de novo. O histórico fica em `controle/empresas-vistas.json` e é consultado com `python3 scripts/empresas_vistas.py`.

## Passo 0 — Preflight (só o básico)

1. Leia e siga `skills/_shared/preflight-basico.md` (pasta do projeto e `perfil.local.md`). Esta skill NÃO exige Chrome nem LinkedIn: não confira login e não peça para a pessoa entrar no LinkedIn.
2. **Chrome (opcional).** As fontes do Passo 2 são pesquisadas com WebSearch e WebFetch. O Chrome só ajuda em páginas que bloqueiam o WebFetch (ex.: Clutch) e na fonte 6 (LinkedIn Jobs). Para saber se ele está disponível, carregue as ferramentas do Chrome (`select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__get_page_text`) e chame `tabs_context_mcp` UMA vez:
   - se funcionar: pode usar o Chrome nessas páginas. O LinkedIn Jobs só entra se a página abrir já logada; se cair na tela de login, pule essa fonte (não peça login). No LinkedIn, SÓ LEITURA: nunca clique em candidatar-se, seguir, conectar ou enviar;
   - se não funcionar (ferramentas ausentes ou erro): siga só com WebSearch e WebFetch, sem parar e sem pedir nada.
   Anote numa lista cada fonte que ficou de fora e o motivo (ex.: "LinkedIn Jobs (Chrome não conectado)", "Clutch (bloqueou o acesso sem navegador)"). Essa lista vai para a planilha no Passo 3.

## Passo 1 — Perguntas iniciais (UMA mensagem só)

Leia `perfil.local.md`. Monte UMA mensagem com as 7 perguntas abaixo, numeradas, cada uma com exemplo e, quando o PERFIL tiver o dado, o valor padrão entre colchetes ("[padrão do seu perfil: ...] — responda 'ok' para manter"):

1. **Tecnologia/plataforma** (ex.: "Magento / Adobe Commerce", "VTEX", "Shopify Plus", "SAP Commerce"). Padrão: o primeiro item de `tecnologias_principais`.
2. **País ou região** (ex.: "Brasil", "Portugal", "América Latina", "Sul do Brasil"). Padrão: `pais_trabalho`.
3. **Tipos de empresa desejados** (pode escolher vários, ou "todos"): agências especialistas; consultorias/integradoras grandes; agências multiplataforma; marcas/varejistas que usam a tecnologia; empresas com vaga aberta; internacionais que contratam remoto na região; ecossistema (módulos, plataformas, ferramentas sobre a tecnologia).
4. **Objetivo**: vaga, parceria, freela ou todos.
5. **Empresas a excluir** (ex.: "Empresa X, Empresa Y"). Padrão: `empresas_excluidas`.
6. **Ex-empregadores** (entram na planilha marcados em Observação). Padrão: `ex_empregadores`.
7. **Quantas empresas NOVAS você quer nesta planilha? (só contam empresas que não estão nas suas planilhas anteriores)** Obrigatória, um número inteiro de 1 a 500 (ex.: 30). Sem padrão do perfil; se o comando veio com `limite N`, mostre "[informado no comando: N] — responda 'ok' para manter".

Espere a resposta. Não pesquise antes. Se a resposta da pergunta 7 faltar ou não for um inteiro de 1 a 500, repita SÓ a pergunta 7 (sem refazer as outras) até vir um valor válido. Esse valor é a **meta** (N).

## Passo 1.5 — Preparar o histórico e a busca

1. Se já existir `controle/empresas-coletadas.json` (de uma busca anterior), renomeie para `controle/empresas-coletadas-AAAA-MM-DD-HHMM.json` com a data e hora de agora. Nunca apague esse arquivo.
2. Rode `python3 scripts/empresas_vistas.py montar` (lê todas as `empresas-*.xlsx` da pasta, o `controle/progresso.json` e as coletas anteriores). Guarde a linha "Empresas já vistas: ...".
3. Rode `python3 scripts/empresas_vistas.py iniciar --meta N`.
4. Comece um `controle/empresas-coletadas.json` novo com `[]`.

## Passo 2 — Pesquisa (fontes nesta ordem)

Registre cada empresa NOVA encontrada no arquivo de trabalho `controle/empresas-coletadas.json` (lista de objetos com `empresa`, `tipo`, `cidade_uf`, `evidencia`, `confianca`, `serve_para`, `observacao`, `fonte` e, se souber, `site` = site oficial da empresa, usado para achar duplicatas). Grave o arquivo a cada empresa nova, para não perder o trabalho se a sessão cair.

### Para cada empresa candidata (antes de pesquisar qualquer coisa sobre ela)
1. Rode `python3 scripts/empresas_vistas.py checar "<nome>"` (acrescente `--site <url>` se já souber o site oficial pela própria página da fonte).
2. Se imprimir `VISTA`: descarte na hora. Nenhum WebFetch, WebSearch ou Chrome sobre essa empresa. Siga para a próxima candidata.
3. Se imprimir `NOVA`: aí sim confira a evidência e a fonte. Se ela for válida (evidência concreta e link), grave em `controle/empresas-coletadas.json` e rode `python3 scripts/empresas_vistas.py registrar --resultado nova --nome "<nome>" --site "<site oficial>" --fonte "<fonte>"` (omita `--site` se não souber). Se não for válida, não grave nem registre como nova.

### Depois de CADA busca (cada WebSearch, página de diretório ou página de resultados)
1. Se essa busca não trouxe nenhuma empresa nova válida, rode `python3 scripts/empresas_vistas.py registrar --resultado vazia --fonte "<fonte>"`.
2. Rode `python3 scripts/empresas_vistas.py status`. Se imprimir `PARAR:<motivo>`, pare de pesquisar e vá direto para o Passo 3. Se imprimir `CONTINUAR`, siga.
   Motivos: `META_ATINGIDA` (chegou às N novas), `SEM_NOVIDADE_5MIN` (5 minutos sem empresa nova), `5_BUSCAS_VAZIAS` (5 buscas seguidas sem empresa nova).
3. Se as 7 fontes acabarem antes de o `status` mandar parar, vá para o Passo 3 do mesmo jeito (motivo: fontes esgotadas).

1. **Diretório oficial de parceiros da tecnologia** (ex.: Adobe Solution Partner Directory para Magento/Adobe Commerce; VTEX Partners; Shopify Partners Directory), filtrado pelo país/região.
2. **Clutch**: página da tecnologia no país (ex.: `clutch.co/br/developers/magento`) e nas principais cidades da região.
3. **TheirStack**: página da tecnologia no país (ex.: `theirstack.com/en/technology/magento/br`), empresas que usam ou contratam a tecnologia.
4. **Eventos da comunidade**: patrocinadores e palestrantes (ex.: Meet Magento, Adobe Summit, VTEX Day, meetups locais).
5. **Parceiros de ferramentas do ecossistema** (ex.: parceiros Hyvä para Magento; parceiros de módulos, gateways e ERPs conhecidos da tecnologia).
6. **Vagas abertas que citam a tecnologia** no país: Gupy, Glassdoor, sites de carreira, TheirStack Jobs e, se o Chrome estiver conectado e o LinkedIn já logado, LinkedIn Jobs (só leitura). **Nunca use o Indeed** (nem os outros de `fontes_proibidas` do PERFIL).
7. **Cases públicos de agências** (páginas de cases, portfólios, notícias de lançamento de lojas) para achar marcas/varejistas que usam a tecnologia.

Pare SÓ pelas regras acima (o `status`, ou as fontes esgotadas). Diga no resumo em qual fonte isso aconteceu.

### Regras de cada linha
- **Empresa**: nome comercial atual (se mudou de nome ou foi comprada, use o atual e explique em Observação).
- **Tipo**: um destes: "Agência especialista", "Consultoria/integradora grande", "Agência digital multiplataforma", "Marca/varejista que usa a tecnologia", "Empresa com vaga aberta", "Internacional que contrata remoto na região", "Ecossistema (módulo/plataforma sobre a tecnologia)".
- **Cidade/UF**: da sede ou do escritório na região; "Remoto" se não houver.
- **Evidência**: o fato concreto que liga a empresa à tecnologia (ex.: "Adobe Silver Solution Partner", "vaga 'Dev Magento Pleno' aberta em 10/2026", "loja oficial roda Magento 2 (requirejs-config no HTML)").
- **Confiança**: "Certeza" = evidência direta e atual (vaga aberta, site oficial, case, diretório oficial); "Provável" = evidência antiga (mais de 2 anos) ou indireta. Linhas "Provável" ficam em amarelo.
- **Serve para**: "Vaga", "Vaga + parceria", "Freela/parceria white-label" ou "Prospecção direta (loja)", de acordo com o tipo e o objetivo escolhido.
- **Observação**: o que mais importa saber (ex.: "Ex-empregador", "comprada pela X em 2024", "só contrata PJ").
- **Fonte**: o link (URL completa) onde está a evidência. Linha sem link NÃO entra.
- Para conferir se uma loja usa a tecnologia, prefira marcadores específicos no HTML (para Magento: `Magento_`, `mage/cookies`, `requirejs-config`, `static/version`), nunca palavras genéricas.
- Nada inventado: se não achou evidência, a empresa não entra. Sem duplicatas (mesmo nome ou mesmo domínio), nem com as planilhas anteriores (o `checar` cuida disso).
- `site` é só o site oficial da empresa, nunca o link da Fonte (diretório, Clutch, vaga).
- Empresas a excluir não entram. Ex-empregadores entram com "Ex-empregador" em Observação.

## Passo 3 — Gerar a planilha

1. Nome do arquivo: `empresas-<tecnologia>-<pais>.xlsx`, tudo minúsculo, sem acento, palavras separadas por hífen, só a primeira palavra da tecnologia (ex.: `empresas-magento-brasil.xlsx`, `empresas-vtex-portugal.xlsx`). Se esse arquivo já existir, use `-2`, `-3`… (o primeiro livre): rode `python3 scripts/empresas_vistas.py proximo-arquivo <nome>` e use o nome que ele imprimir. Nunca sobrescreva uma planilha.
2. Numeração: rode `python3 scripts/empresas_vistas.py proximo-numero`. Ele imprime o maior número já usado em `progresso.json > empresas` e nas planilhas anteriores, mais 1. Assim a coluna `#` não colide com os `relatorios/<numero>-<empresa>.md` do `/next-companies`.
3. Rode:
   `python3 scripts/montar_planilha.py controle/empresas-coletadas.json <arquivo.xlsx> --numero-inicial <número do item 2> --titulo "<tecnologia> / <país>" --excluir "<A;B>" --ex-empregadores "<C;D>" --fontes-fora "<fonte (motivo);fonte (motivo)>"`
   (`--fontes-fora` = a lista do Passo 0.2; sem fontes de fora, omita a opção.) Se o script sair com "Arquivo já existe", volte ao item 1.
   O script grava a aba `Empresas` (colunas `#`, `Empresa`, `Tipo`, `Cidade/UF`, `Evidência`, `Confiança`, `Serve para`, `Observação`, `Fonte`) e a aba `Resumo` (contagem por tipo, por confiança, por "Serve para", as fontes que ficaram de fora e a legenda), remove duplicatas, descarta linhas sem fonte e excluídas, marca ex-empregadores e pinta "Provável" de amarelo. Ele também cria `controle/progresso.json` vazio e pronto para o `/next-companies`, se ainda não existir (nunca sobrescreve).
4. Atualize o campo `planilha_empresas` do `perfil.local.md` com o nome do arquivo NOVO (só esse campo; não mexa em mais nada do perfil).
5. Abra a planilha gerada com openpyxl e confira: número de linhas, toda linha com Fonte começando com `http`, nenhum nome repetido.

## Passo 4 — Resposta

Responda só com:
- "Achei <X> de <N> empresas novas. Parei por: <motivo em português>. Última fonte consultada: <fonte>. Empresas descartadas por já terem sido vistas: <Y>."
  X = linhas gravadas na planilha; N = a meta; Y = tamanho da lista `descartadas_vistas` de `controle/busca-estado.json` (0 se não existir); a última fonte é `ultima_fonte` desse arquivo. Motivo em português: `META_ATINGIDA` = "meta atingida"; `SEM_NOVIDADE_5MIN` = "5 minutos sem empresa nova"; `5_BUSCAS_VAZIAS` = "5 buscas seguidas sem empresa nova"; fontes esgotadas = "todas as fontes foram consultadas".
- "<X> empresas (<x> Certeza, <y> Provável)."
- Tabela curta: contagem por Tipo e por "Serve para".
- As fontes usadas, as que ficaram de fora (com o motivo) e onde a pesquisa parou.
- Empresas que ficaram de fora e o motivo (excluídas, sem fonte, duplicadas).
- E termine com esta frase, trocando só o caminho:
  "Sua planilha está pronta: <caminho do arquivo>. Você pode usar a lista e fazer os contatos por conta própria, ou deixar o robô pesquisar cada empresa e preparar os rascunhos: entre no LinkedIn no Chrome e rode /next-companies."
