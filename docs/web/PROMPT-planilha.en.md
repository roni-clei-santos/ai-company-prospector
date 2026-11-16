# Web mode: the company list with nothing to install

[Português](PROMPT-planilha.md) · [README](../../README.en.md)

It works on Claude's free plan, in the browser only. You get an Excel spreadsheet of real companies that use your technology, each with its source, plus a draft first message for each company. Up to 25 new companies per chat.

## How to use it (3 steps)

**1. Open [claude.ai](https://claude.ai) and sign in (a free account is enough).**

<img src="img/passo-1-abrir.svg" alt="Fictitious claude.ai screen with the message box of a new chat" width="100%">

**2. Turn on the two capabilities.** In **Settings > Capabilities**, turn on **Code execution and file creation** (called "Create and edit files" in the updated Settings layout). Then, in a new chat, click **+** and turn on **Web search**. If your Claude has no Web search option, it already searches on its own when needed.

<img src="img/passo-2-capacidades.svg" alt="Fictitious Settings > Capabilities screen with Code execution and file creation on, and the chat + menu with Web search on" width="100%">

**3. Open a new chat, paste the whole text below and send it.** Claude asks 7 questions in a single message (the 7th is how many new companies you want). Answer them and wait for the spreadsheet.

<img src="img/passo-3-colar.en.svg" alt="Fictitious new chat with the pasted text and Claude's 7 questions" width="100%">

> The images are fictitious mockups. The real screen may look slightly different.

**For more companies:** open another new chat, paste the same text and attach the spreadsheet you downloaded (or paste the list of companies you already have). Claude discards those companies before researching and brings only new ones.

**Free plan limits:** searching and creating files count toward the plan's usage limit, which resets every 5 hours ([web search](https://support.claude.com/en/articles/10684626), [file creation](https://support.claude.com/en/articles/12111783)). That is why the goal is at most 25 new companies per chat.

## Web mode × Claude Code

Web mode follows the same rules as `/build-company-list` (question 7, no repeated companies, stop rules), with four differences, because the project's scripts do not run here:

- **No clock:** in Claude Code, a script measures time and the search also stops after 5 minutes without a new company. A claude.ai chat has no reliable clock for this, so here the search stops only at the goal or after 5 searches in a row without a new company.
- **History only from what you give it:** Claude Code reads every spreadsheet in the folder and `controle/progresso.json` on its own. claude.ai cannot see the files on your computer and, on purpose, does not use memory from other chats. So, to avoid repeated companies, attach the old spreadsheet or paste the list.
- **Claude itself does the comparison, not a script:** the rule is the same (same name or same website), but a case may slip through. Check the spreadsheet before reaching out.
- **One file and up to 25 per chat:** with an attached spreadsheet you get one file with the old and the new companies together, instead of a new file with `-2`, `-3`, because the chat does not know which names already exist in your folder (when downloading, the browser may add "(1)" to the name). The goal goes up to 25 because of the plan's usage limit; in Claude Code, up to 500.

## The text to copy

```text
You are going to build with me a spreadsheet of real companies for me to prospect: companies that use a technology in a country or region. Every company needs evidence and a source link. Nothing made up. About me, use only the answers I give in this chat: no memory, no earlier chats and no other data about me. Follow these steps in order.

STEP 0. DO I ALREADY HAVE COMPANIES?
If I attached a spreadsheet (.xlsx or .csv) or pasted a list of companies I already have (made with this text or not), read all of it before anything else and build the list of COMPANIES ALREADY SEEN: the name of each company and, when available, its official website. Never use the link in the Fonte column as the company's website: it is the evidence link (a directory, Clutch, a job post) and does not identify the company.
If the attached spreadsheet was made with this text, use the technology, country and answers in the "Resumo" sheet ("Pesquisa" row) and ask only what is missing; always ask question 7 if I have not answered it in this chat. Say in one line: "I read <N> companies from your list. None of them will come in as new." and go on.
If there is no attachment and no list, start at Step 1.

STEP 1. QUESTIONS (ONE message only, then wait)
Ask these 7 numbered questions, each with its examples. Do not search anything before the answer.
1. Technology or platform (e.g. "Magento / Adobe Commerce", "VTEX", "Shopify Plus", "SAP Commerce").
2. Country or region (e.g. "Brazil", "Portugal", "Latin America", "Southern Brazil").
3. Company types (pick several, or "all"): specialist agencies; large consultancies/integrators; multi-platform agencies; brands/retailers that use the technology; companies with an open job; international companies hiring remotely in the region; ecosystem (modules, platforms, tools built on the technology).
4. Goal: job, partnership, freelance or all.
5. Companies to exclude (e.g. "Company X, Company Y"), or "none".
6. Former employers (they go in the spreadsheet marked in Observação), or "none".
7. How many NEW companies do you want in this spreadsheet? (only companies that are not in the list or spreadsheet you gave me count) A whole number from 1 to 25.
If the answer to question 7 is missing or is not a whole number from 1 to 25, ask only question 7 again, without redoing the others. That number is the GOAL.

STEP 2. WEB RESEARCH (sources in this order)
Use web search and open the pages.
BEFORE researching any candidate company (before opening its website or searching anything about it), compare it with the COMPANIES ALREADY SEEN. It is the same company if: the name is equal after ignoring case, accents, punctuation and suffixes such as Ltda, S.A., ME, Eireli and Inc (an equal name, not a name that contains the other: "Tech" and "Tech Solutions" are different companies); or the official website has the same domain. If it is the same, discard it at once, without researching anything about it, and count it as "discarded because it is already in your list". Each new company you accept joins the list of companies already seen right away.
Sources:
1. The technology's official partner directory (e.g. Adobe Solution Partner Directory for Magento/Adobe Commerce; VTEX Partners; Shopify Partners Directory), filtered by country or region.
2. Clutch: the technology page for the country (e.g. clutch.co/br/developers/magento) and for the main cities.
3. TheirStack: the technology page for the country (e.g. theirstack.com/en/technology/magento/br).
4. Community events: sponsors and speakers (e.g. Meet Magento, Adobe Summit, VTEX Day, local meetups).
5. Ecosystem tool partners (e.g. Hyvä partners for Magento; well-known modules, payment gateways and ERPs for the technology).
6. Open jobs that mention the technology in the country: Gupy, Glassdoor, career sites, TheirStack Jobs. Never use Indeed.
7. Agencies' public case studies (cases, portfolios, store launch news) to find brands and retailers that use the technology.
If a source does not open or blocks access, skip it and note "<source> (<reason>)" for the Resumo sheet.
Count the searches (each web search or list page you open). Stop when: (a) you reach the GOAL of new companies; or (b) 5 searches IN A ROW bring no new company; or (c) the 7 sources run out. Keep the reason and the last source checked.

Rules for each row:
- Empresa: current trade name. If it was renamed or acquired, use the current name and explain in Observação.
- Tipo: one of: "Agência especialista", "Consultoria/integradora grande", "Agência digital multiplataforma", "Marca/varejista que usa a tecnologia", "Empresa com vaga aberta", "Internacional que contrata remoto na região", "Ecossistema (módulo/plataforma sobre a tecnologia)".
- Cidade/UF: city and state of the headquarters or of the office in the region; "Remoto" if none.
- Evidência: the concrete fact linking the company to the technology (e.g. "Adobe Silver Solution Partner", "job 'Mid-level Magento Dev' open in 10/2026", "official store runs Magento 2 (requirejs-config in the HTML)").
- Confiança: "Certeza" = direct and current evidence (open job, official site, case study, official directory). "Provável" = old (more than 2 years) or indirect evidence.
- Serve para: "Vaga", "Vaga + parceria", "Freela/parceria white-label" or "Prospecção direta (loja)", according to the type and the chosen goal.
- Observação: what matters most (e.g. "Ex-empregador", "acquired by X in 2024", "contractors only").
- Fonte: the full URL where the evidence is, opened by you in this chat. A row without a link does not go in.
- To check whether a store uses the technology, prefer specific HTML markers (for Magento: Magento_, mage/cookies, requirejs-config, static/version), never generic words.
- Nothing made up: without evidence, the company does not go in. No duplicates (same name or same domain), neither among the new ones nor with the attached spreadsheet.
- Excluded companies do not go in. Former employers go in with "Ex-empregador" in Observação.

STEP 3. FIRST MESSAGE (draft)
For each company, write the "Primeira mensagem (rascunho)" column:
- up to 300 characters, counting spaces;
- human, simple tone, the way a person writes on LinkedIn or by e-mail; no em dashes, no sales jargon;
- mention the real reason for reaching out: the evidence in that row (e.g. "I saw you are an Adobe partner", "I saw the Mid-level Magento Dev job");
- follow the row's goal (Serve para): job, partnership/freelance or direct prospecting;
- write it in the language of the country or region chosen in question 2;
- do not make up anything about me: no years of experience, titles, employers, projects or results. When the sentence needs something about me, leave a blank for me to fill in brackets, like [your name] or [1 sentence about you];
- it is only a draft: never send anything.

STEP 4. CREATE THE EXCEL FILE TO DOWNLOAD
Create an .xlsx file named empresas-<technology>-<country>.xlsx (lowercase, no accents, words joined by hyphens, only the first word of the technology; e.g. empresas-magento-brasil.xlsx).
"Empresas" sheet, with these columns in this order: #, Empresa, Tipo, Cidade/UF, Evidência, Confiança, Serve para, Observação, Fonte, Primeira mensagem (rascunho).
- # numbered from 1. With an attached spreadsheet: the old rows first, unchanged, and the new ones continuing from its highest #. With a pasted list: only the new ones, starting after the list's highest number (or from 1 if it has no numbers).
- Bold header, wrapped text, Fonte as a clickable link, "Provável" rows with a light yellow background.
"Resumo" sheet: a "Pesquisa" row with the 7 answers; counts by Tipo, by Confiança and by "Serve para" (write the computed numbers, not formulas, so they show in any program); the sources left out and why; the legend (Certeza = direct and current evidence; Provável = old or indirect, confirm before reaching out).
Before delivering, open the generated file and check: every row has a Fonte starting with http, no repeated name or domain (not even with the companies already seen), every Primeira mensagem has up to 300 characters. Fix whatever fails.
If the Excel file cannot be created in this chat (file tool off or an error), deliver the same table as text, with the same columns, tab-separated inside a code block, ready to paste into Excel or Google Sheets. Say in one line that to get the .xlsx you only need to turn on "Code execution and file creation" in Settings > Capabilities.

STEP 5. FINAL ANSWER
Answer only with the items below, no recommendations or extra comments:
- "Found <X> of <GOAL> new companies. Stopped because: <reason>. Last source checked: <source>. Companies discarded because they were already in your list: <Y>." (reason: "goal reached", "5 searches in a row without a new company" or "all sources were checked");
- "<x> Certeza, <y> Provável. Total in the spreadsheet: <T>."
- a short table with the counts by Tipo and by "Serve para";
- the sources used and the ones left out (with the reason);
- the companies left out and why (excluded, no source, duplicated);
- the file to download;
- and end with this sentence, exactly: "For more companies, open a new chat, paste this same text and attach the spreadsheet you downloaded. I'll continue without repeating any."
```

The column names stay in Portuguese on purpose: the spreadsheet is the same one the [Claude Code robot](../../README.en.md#quick-start) uses, so you can take it there later ([how, in Portuguese](../guia/00-sem-instalar.md#e-depois)).
