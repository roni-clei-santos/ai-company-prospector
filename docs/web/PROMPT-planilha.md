# Modo web: a lista de empresas sem instalar nada

[English](PROMPT-planilha.en.md) · [Guia: sem instalar](../guia/00-sem-instalar.md) · [README](../../README.md)

Funciona no plano grátis do Claude, só com o navegador. Você recebe uma planilha Excel com empresas reais que usam a sua tecnologia, cada uma com a fonte, e um rascunho de primeira mensagem para cada empresa. São até 25 empresas novas por conversa.

## Como usar (3 passos)

**1. Abra o [claude.ai](https://claude.ai) e entre na sua conta (a grátis serve).**

<img src="img/passo-1-abrir.svg" alt="Tela fictícia do claude.ai com o campo de mensagem de uma conversa nova" width="100%">

**2. Ligue as duas capacidades.** Em **Settings > Capabilities**, ligue **Code execution and file creation** (na versão nova das configurações, o nome é "Create and edit files"). Depois, numa conversa nova, clique no **+** e ligue **Web search**. Se o seu Claude não mostrar a opção de Web search, ele já pesquisa sozinho quando precisa.

<img src="img/passo-2-capacidades.svg" alt="Tela fictícia de Settings > Capabilities com Code execution and file creation ligado e o menu + da conversa com Web search ligado" width="100%">

**3. Abra uma conversa nova, cole o texto abaixo inteiro e envie.** O Claude vai fazer 7 perguntas numa mensagem só (a 7ª é quantas empresas novas você quer). Responda e espere a planilha.

<img src="img/passo-3-colar.svg" alt="Tela fictícia de uma conversa nova com o texto colado e as 7 perguntas do Claude" width="100%">

> As imagens são ilustrações fictícias. A tela real pode mudar um pouco.

**Para mais empresas:** abra outra conversa nova, cole o mesmo texto e anexe a planilha que você baixou (ou cole a lista das empresas que você já tem). O Claude descarta essas empresas antes de pesquisar e só traz novas.

**Limites do plano grátis:** a pesquisa e a criação de arquivos contam no limite de uso do plano, que se renova a cada 5 horas ([web search](https://support.claude.com/en/articles/10684626), [criação de arquivos](https://support.claude.com/en/articles/12111783)). Por isso a meta é de no máximo 25 empresas novas por conversa.

## Modo web × Claude Code

O Modo web segue as mesmas regras do `/build-company-list` (pergunta 7, não repetir empresas, regras de parada), com quatro diferenças, porque aqui não rodam os scripts do projeto:

- **Sem relógio:** no Claude Code, um script mede o tempo e a busca também para depois de 5 minutos sem empresa nova. Numa conversa do claude.ai não há esse relógio confiável, então aqui a busca para só pela meta ou depois de 5 buscas seguidas sem empresa nova.
- **Histórico só com o que você der:** o Claude Code lê sozinho todas as planilhas da pasta e o `controle/progresso.json`. O claude.ai não vê os arquivos do seu computador e, de propósito, não usa memória de outras conversas. Por isso, para não repetir empresas, anexe a planilha antiga ou cole a lista.
- **A comparação é feita pelo próprio Claude, não por um script:** a regra é a mesma (nome igual ou mesmo site), mas pode escapar algum caso. Confira a planilha antes de abordar.
- **Um arquivo só e até 25 por conversa:** com planilha anexada, você recebe um arquivo com as antigas e as novas juntas, em vez de um arquivo novo com `-2`, `-3`, porque a conversa não sabe quais nomes já existem na sua pasta (ao baixar, o navegador pode acrescentar "(1)" ao nome). A meta vai até 25 por causa do limite de uso do plano; no Claude Code, vai até 500.

## O texto para copiar

```text
Você vai montar comigo uma planilha de empresas reais para eu prospectar: empresas que usam uma tecnologia num país ou região. Toda empresa precisa ter evidência e link da fonte. Nada inventado. Sobre mim, use só as respostas que eu der nesta conversa: não use memória, conversas anteriores nem nenhum outro dado meu. Siga estas etapas na ordem.

ETAPA 0. EU JÁ TENHO EMPRESAS?
Se eu anexei uma planilha (.xlsx ou .csv) ou colei uma lista de empresas que eu já tenho (feita com este texto ou não), leia tudo antes de qualquer coisa e monte a lista de EMPRESAS JÁ VISTAS: o nome de cada empresa e, quando houver, o site oficial dela. Nunca use o link da coluna Fonte como site da empresa: ele é o link da evidência (um diretório, o Clutch, uma vaga) e não identifica a empresa.
Se a planilha anexada foi feita com este texto, use a tecnologia, o país e as respostas da aba "Resumo" (linha "Pesquisa") e pergunte só o que faltar; a pergunta 7 você sempre faz, se eu não respondi nesta conversa. Diga numa linha: "Li <N> empresas da sua lista. Nenhuma delas vai entrar como nova." e siga.
Se não houver anexo nem lista, comece pela Etapa 1.

ETAPA 1. PERGUNTAS (UMA mensagem só, e depois espere)
Faça estas 7 perguntas numeradas, cada uma com os exemplos. Não pesquise nada antes da resposta.
1. Tecnologia ou plataforma (ex.: "Magento / Adobe Commerce", "VTEX", "Shopify Plus", "SAP Commerce").
2. País ou região (ex.: "Brasil", "Portugal", "América Latina", "Sul do Brasil").
3. Tipos de empresa (pode escolher vários, ou "todos"): agências especialistas; consultorias/integradoras grandes; agências multiplataforma; marcas/varejistas que usam a tecnologia; empresas com vaga aberta; internacionais que contratam remoto na região; ecossistema (módulos, plataformas, ferramentas sobre a tecnologia).
4. Objetivo: vaga, parceria, freela ou todos.
5. Empresas a excluir (ex.: "Empresa X, Empresa Y"), ou "nenhuma".
6. Ex-empregadores (entram na planilha marcados em Observação), ou "nenhum".
7. Quantas empresas NOVAS você quer nesta planilha? (só contam empresas que não estão na lista ou planilha que você me deu) Um número inteiro de 1 a 25.
Se a resposta da pergunta 7 faltar ou não for um inteiro de 1 a 25, repita só a pergunta 7, sem refazer as outras. Esse número é a META.

ETAPA 2. PESQUISA NA WEB (fontes nesta ordem)
Use a busca na web e abra as páginas.
ANTES de pesquisar qualquer empresa candidata (antes de abrir o site dela ou buscar algo sobre ela), compare com as EMPRESAS JÁ VISTAS. É a mesma empresa se: o nome for igual depois de ignorar maiúsculas, acentos, pontuação e sufixos como Ltda, S.A., ME, Eireli e Inc (nome igual, não um nome que contém o outro: "Tech" e "Tech Solutions" são empresas diferentes); ou o site oficial tiver o mesmo domínio. Se for a mesma, descarte na hora, sem pesquisar nada sobre ela, e conte como "descartada por já estar na sua lista". Cada empresa nova que você aceitar entra na lista de já vistas na mesma hora.
Fontes:
1. Diretório oficial de parceiros da tecnologia (ex.: Adobe Solution Partner Directory para Magento/Adobe Commerce; VTEX Partners; Shopify Partners Directory), filtrado pelo país ou região.
2. Clutch: página da tecnologia no país (ex.: clutch.co/br/developers/magento) e nas principais cidades.
3. TheirStack: página da tecnologia no país (ex.: theirstack.com/en/technology/magento/br).
4. Eventos da comunidade: patrocinadores e palestrantes (ex.: Meet Magento, Adobe Summit, VTEX Day, meetups locais).
5. Parceiros de ferramentas do ecossistema (ex.: parceiros Hyvä para Magento; módulos, gateways e ERPs conhecidos da tecnologia).
6. Vagas abertas que citam a tecnologia no país: Gupy, Glassdoor, sites de carreira, TheirStack Jobs. Nunca use o Indeed.
7. Cases públicos de agências (cases, portfólios, notícias de lançamento de lojas) para achar marcas e varejistas que usam a tecnologia.
Se uma fonte não abrir ou bloquear o acesso, pule e anote "<fonte> (<motivo>)" para a aba Resumo.
Conte as buscas (cada pesquisa na web ou página de lista que você abrir). Pare quando: (a) chegar à META de empresas novas; ou (b) 5 buscas SEGUIDAS não trouxerem nenhuma empresa nova; ou (c) acabarem as 7 fontes. Guarde o motivo e a última fonte consultada.

Regras de cada linha:
- Empresa: nome comercial atual. Se mudou de nome ou foi comprada, use o atual e explique em Observação.
- Tipo: um destes: "Agência especialista", "Consultoria/integradora grande", "Agência digital multiplataforma", "Marca/varejista que usa a tecnologia", "Empresa com vaga aberta", "Internacional que contrata remoto na região", "Ecossistema (módulo/plataforma sobre a tecnologia)".
- Cidade/UF: da sede ou do escritório na região; "Remoto" se não houver.
- Evidência: o fato concreto que liga a empresa à tecnologia (ex.: "Adobe Silver Solution Partner", "vaga 'Dev Magento Pleno' aberta em 10/2026", "loja oficial roda Magento 2 (requirejs-config no HTML)").
- Confiança: "Certeza" = evidência direta e atual (vaga aberta, site oficial, case, diretório oficial). "Provável" = evidência antiga (mais de 2 anos) ou indireta.
- Serve para: "Vaga", "Vaga + parceria", "Freela/parceria white-label" ou "Prospecção direta (loja)", de acordo com o tipo e o objetivo escolhido.
- Observação: o que mais importa saber (ex.: "Ex-empregador", "comprada pela X em 2024", "só contrata PJ").
- Fonte: a URL completa onde está a evidência, aberta por você nesta conversa. Linha sem link não entra.
- Para conferir se uma loja usa a tecnologia, prefira marcadores específicos no HTML (para Magento: Magento_, mage/cookies, requirejs-config, static/version), nunca palavras genéricas.
- Nada inventado: sem evidência, a empresa não entra. Sem duplicatas (mesmo nome ou mesmo domínio), nem entre as novas nem com as da planilha anexada.
- Empresas a excluir não entram. Ex-empregadores entram com "Ex-empregador" em Observação.

ETAPA 3. PRIMEIRA MENSAGEM (rascunho)
Para cada empresa, escreva a coluna "Primeira mensagem (rascunho)":
- até 300 caracteres, contando espaços;
- tom humano e simples, como uma pessoa escreveria no LinkedIn ou por e-mail; sem travessão longo, sem jargão de vendas;
- cite o motivo real do contato: a evidência daquela linha (ex.: "vi que vocês são parceiros Adobe", "vi a vaga de Dev Magento Pleno");
- siga o objetivo da linha (Serve para): vaga, parceria/freela ou prospecção direta;
- escreva no idioma do país ou região da pergunta 2;
- não invente nada sobre mim: nada de anos de experiência, cargos, empresas, projetos ou resultados. Quando a frase precisar de um dado meu, use um espaço para eu preencher entre colchetes, como [seu nome] ou [1 frase sobre você];
- é só um rascunho: nunca envie nada.

ETAPA 4. GERAR O EXCEL PARA BAIXAR
Gere um arquivo .xlsx com o nome empresas-<tecnologia>-<país>.xlsx (minúsculo, sem acento, palavras com hífen, só a primeira palavra da tecnologia; ex.: empresas-magento-brasil.xlsx).
Aba "Empresas", com estas colunas nesta ordem: #, Empresa, Tipo, Cidade/UF, Evidência, Confiança, Serve para, Observação, Fonte, Primeira mensagem (rascunho).
- # numerado a partir de 1. Com planilha anexada: as linhas antigas primeiro, sem mudar nada nelas, e as novas continuando do maior # dela. Com lista colada: só as novas, a partir do maior número da lista (ou de 1, se ela não tiver números).
- Cabeçalho em negrito, texto com quebra de linha, Fonte como link clicável, linhas "Provável" com fundo amarelo claro.
Aba "Resumo": uma linha "Pesquisa" com as 7 respostas; contagem por Tipo, por Confiança e por "Serve para" (grave os números já calculados, não fórmulas, para aparecerem em qualquer programa); as fontes que ficaram de fora e o motivo; a legenda (Certeza = evidência direta e atual; Provável = antiga ou indireta, confirmar antes de abordar).
Antes de entregar, abra o arquivo gerado e confira: toda linha tem Fonte começando com http, nenhum nome ou domínio repetido (nem com as empresas já vistas), toda Primeira mensagem tem até 300 caracteres. Corrija o que falhar.
Se não for possível gerar o Excel nesta conversa (ferramenta de arquivos desligada ou erro), entregue a mesma tabela em texto, com as mesmas colunas, separada por tabulação dentro de um bloco de código, pronta para copiar e colar no Excel ou no Google Planilhas. Diga numa linha que, para receber o .xlsx, basta ligar "Code execution and file creation" em Settings > Capabilities.

ETAPA 5. RESPOSTA FINAL
Responda só com os itens abaixo, sem recomendações nem comentários extras:
- "Achei <X> de <META> empresas novas. Parei por: <motivo>. Última fonte consultada: <fonte>. Empresas descartadas por já estarem na sua lista: <Y>." (motivo: "meta atingida", "5 buscas seguidas sem empresa nova" ou "todas as fontes foram consultadas");
- "<x> Certeza, <y> Provável. Total na planilha: <T>."
- uma tabela curta com a contagem por Tipo e por "Serve para";
- as fontes usadas e as que ficaram de fora (com o motivo);
- as empresas que ficaram de fora e o motivo (excluídas, sem fonte, duplicadas);
- o arquivo para baixar;
- e termine com esta frase, exatamente: "Para mais empresas, abra uma conversa nova, cole este mesmo texto e anexe a planilha que você baixou. Eu continuo sem repetir nenhuma."
```

Os nomes das colunas são os mesmos da planilha do [robô no Claude Code](../../README.md#começo-rápido): se um dia você passar para ele, a planilha baixada serve lá também ([como levar](../guia/00-sem-instalar.md#e-depois)).
