# FIT Thesis Workflows

Konverzační workflow pro vedoucí a oponenty BP/DP prací.

Tento repozitář není studentská aplikace, runbook skriptů ani stroj na posudky.
Je to pracovní vrstva pro vedoucí a oponenty: pomáhá rychleji projít zadání,
PDF práce, zdroje, kód, starší zpětnou vazbu, Theses.cz report nebo vlastní
poznámky a připravit kvalitní podklady pro další odborné rozhodování.

Podporuje dvě odlišné situace. Vedoucímu může pomáhat průběžně během semestru
nebo celého akademického roku: kontrolovat postup, porovnávat revize, odhalovat
rizika v textu i kódu a formulovat zpětnou vazbu, která studentovi reálně pomůže
práci zlepšit. Oponentovi pomáhá hlavně při jednorázovém závěrečném zhodnocení:
rychle získat přehled, ověřit problematická tvrzení, připravit otázky a podklady
pro férový posudek.

Cílem je ušetřit čas na mechanické kontrole a lépe nasměrovat pozornost
hodnotitele: co si ověřit v práci, kde doplnit vlastní znalost kontextu, co je
potřeba férově kalibrovat a jak studentovi dát co nejužitečnější zpětnou vazbu.
Agent může připravit návrh textu, ale odpovědnost za hodnocení, finální výběr
argumentů a rozhodnutí zůstává na vedoucím nebo oponentovi.

Agent se používá jako chat. Příklady níže jsou inspirace, ne povinný styl
promptu. Můžete psát stručně, průběžně doplňovat materiály, ptát se na detaily
konkrétní práce a nechat agenta, aby si vyžádal chybějící kontext.

Workflow je stavěné tak, aby šlo provozovat s nástrojem, který máte: **Codex**,
**Claude**, nebo obojím (jeden připraví, druhý nezávisle zkontroluje). Obě
varianty pokrývají většinu review rolí. Codex umí všechny; Claude aktuálně 12
z nich (příprava kódu z GitHubu, získávání zdrojů k citacím a příprava
oponentských podkladů zatím jedou na Codexu). U finálních posudkových review
provede podpisové/hashové kroky u Claude nadřazená (parent) session a review
agent píše jen svůj vlastní výstup. Claude review běží na Linuxu/macOS; na
Windows použijte Codex. Automatický výběr nástroje a jeho vynucení se ještě
dolaďuje (vývojově), takže zatím nástroj zvolte v chatu.

## Nejrychlejší cesta

1. Otevřete chat s agentem v tomto repozitáři.
2. Přiložte soubory nebo napište cesty k nim: zadání, aktuální PDF práce,
   zdrojový zip, kód, starší feedback, Theses.cz report, návrh posudku nebo
   vlastní poznámky.
3. Řekněte, co chcete získat: studentskou zpětnou vazbu, formální posudek
   vedoucího, oponentské podklady, revizní diff, kontrolu kódu, kontrolu citací
   nebo review hotového posudku.
4. Workflow samo použije potřebné role agentů a nezávislou kontrolu. Samostatný souhlas s použitím agentů není potřeba; případné omezení delegování napište přímo do požadavku.
5. Agent si doplní chybějící kontext, založí nebo aktualizuje case, zpracuje
   vstupy v ignorovaném workspace a uloží výstupy do aktivního roundu.

Case data pod `cases/` jsou gitignored. Do repozitáře patří workflow, skripty,
šablony a profily, ne studentská PDF, zdrojové zipy, extrakty, kódové
odevzdávky, soukromé poznámky ani generované case výstupy.

## Co můžete napsat

Nemusíte kopírovat přesný formát. Klidně napište jen cíl a přiložte materiály.
Agent se má pokusit vyčíst typ práce, téma, rok a další metadata z podkladů a
doptat se jen na to, co chybí nebo není spolehlivé. Delší příklady pomáhají
hlavně tehdy, když chcete agentovi rovnou předat fázi práce, vlastní poznámky
nebo kalibraci výstupu.

### Studentská zpětná vazba

```text
Připrav studentovi zpětnou vazbu k aktuální verzi BP/DP.

Přikládám zadání, PDF práce, případně zdrojový zip, kód a Theses.cz report.
Moje poznámky k práci a zadání jsou: <kontext, omezení, co si mám podle tebe
ověřit, co už nechci znovu otevírat>.

Pokud je dostupný kód, zkontroluj soulad textu s kódem i kvalitu
implementace. Výsledný feedback napiš tak, abych ho mohl poslat studentovi s
minimální úpravou.
```

Pokud chcete, můžete doplnit i jazyk feedbacku, nestandardní deadline nebo
reviewer profile. Když je nedoplníte, agent je má zkusit zjistit z case a
podkladů; pokud to nejde, řekne, co je skutečný blocker.

Bez vlastního profilu pracuje agent podle obecného výchozího profilu. Jednou vám
nabídne založit si soukromý `profiles/local/default.md` (jak a jak často
konzultujete, co chcete od studentů během roku vidět, váš styl). Vaše další
korekce pak zapisuje buď tam, nebo, pokud jde o obecné pravidlo dobrého výstupu,
přímo do workflow, a pokaždé řekne kam.

### Navazující revize

```text
Tady je aktuální verze práce a předchozí zpětná vazba. Založ nový round ve
stávajícím case, porovnej posun od minule a připrav krátký final-sprint
feedback. Nálezy z nezávislého review oprav.
```

Pokud říkáte, že student něco nově doplnil nebo změnil, agent má nejdřív ověřit,
že v case opravdu existují novější odpovídající podklady. Jinak se má doptat,
nebo jasně označit výstup jako provizorní.

### Příprava na konzultaci

```text
Zítra mám konzultaci s panem Novákem, přikládám aktuální pracovní dokument.
Připrav mi podklady na schůzku. Po schůzce ti sem napíšu, co jsme dohodli.
Pak připrav zpětnou vazbu jako PDF.
```

Agent naimportuje pracovní dokument včetně komentářů a porovná ho s minulou
verzí, zkontroluje, co z minulé dohody student udělal, a připraví stručný
brífink pro vás (`work/meeting_briefing.md`): shrnutí, otázky na studenta,
návrh dohody a seznam zdrojů, které mu musíte dodat (placené články).

Přípravu každé konzultace otevřete v samostatném chatu. Každá další schůzka téhož studenta má vlastní kolo v jeho dosavadním případu. Diktát po schůzce můžete poslat do nového chatu a doporučujeme to: příprava načte do chatu text práce, kód i historii a zpětná vazba po schůzce by je zbytečně nesla v každém dalším kroku. Agent vám proto na konci přípravy nabídne jednořádkový úvod s odkazem na brífink, za který po schůzce připíšete diktát; pokračovat ve stejném chatu jde také. Pokud se k rozpracované schůzce vracíte v jiném chatu, předejte mu odkaz na její brífink. Podle něj agent naváže na správné kolo, i když už připravujete další termín. Po kontrole dostanete odkaz na datovanou přílohu pro studenta. Odeslání potvrdíte zvlášť.

### Oponentské podklady

```text
Připrav interní oponentské podklady pro tuto BP/DP. Přikládám zadání, PDF,
zdroje, kód a případně Theses.cz report podobnosti po odevzdání.
Pokud je dostupný kód, zkontroluj soulad textu s kódem i kvalitu implementace.
Výstup má být interní evidence pro oponenta, ne studentský feedback.
```

### Posudek vedoucího

```text
Připrav draft formálního posudku vedoucího pro IS. Přikládám zadání, aktuální
PDF práce, případně kód a svoje poznámky k aktivitě, samostatnosti, komunikaci,
dokončování, publikacím a navrhované známce/bodům.
Předchozí feedback využij jen tam, kde je z něj a z revizí vidět reakce
studenta; pokud to průkazné není, opři procesní hodnocení o moje poznámky.
```

### Zpětná vazba z oponentského posudku

```text
Mám oponentský posudek k práci, kterou jsem vedl. Přidej ho do case jako
postmortem vstup, porovnej oprávněné výtky s tím, co student dostal v dřívější
zpětné vazbě, a navrhni, které typy problémů máme příště hlídat lépe.

Posudek je zatím draft sdílený oponentem ke konzultaci /
oficiální neveřejná kopie / veřejně dostupný posudek.
```

### Review vlastního posudku

```text
Tady je můj draft oponentského posudku. Zkontroluj férovost, oporu v důkazech,
tón, konzistenci bodů/známky, pokrytí zadání a otázky k obhajobě. Nálezy promítni jen způsobem, který zachová vazbu na podklady a review,
nebo mi vrať blokující připomínky, pokud by bylo potřeba návrh přepracovat ručně.
```

### Zadání nového tématu

```text
Chci vypsat nové téma. Mám nápad, ne hotové zadání. Připrav se mnou podklad
tématu a z něj zadání pro BP i DP variantu a k tomu úvodní brief pro studenta.
Nezveřejňuj nic do IS, jen mi to připrav ke kontrole.
```

Toto je jediný workflow v repozitáři, který zadání vytváří; všechny ostatní
proti existujícímu zadání práci měří. Běží ve vlastním case s
`Case kind: topic-proposal`, bez termínů. Pravidla popisuje
`docs/assignment-authoring.md`. Schválený brief můžete studentovi předat i jako
PDF: řekněte agentovi „dej mi ten brief jako PDF“.

### Úvodní brief k už vypsanému zadání

```text
Student má zadání, které už je vypsané v IS (přikládám PDF zadání). Připrav mu
úvodní brief, případně i literaturu, kterou doplním do IS. Byli jsme spolu na
první schůzce: <co jsme probrali>.
```

Převzaté zadání jde stejnou cestou jako nové téma: agent ho přepíše doslova do
topic case, doplní jen to, co jde v IS ještě upravit, a připraví brief ke
schválení a jako PDF. Do případu studenta ho předá, až potvrdíte, že ho student
dostal a že zadání v IS odpovídá schválené verzi.

### Samostatná otázka nebo dílčí kontrola

```text
Podívej se jen na kapitolu evaluace a řekni mi, jestli metriky a závěry
odpovídají tomu, co je v kódu a v README.
```

```text
Udělej samostatný review kódu pro aktuální round. Odděl nesoulad textu s kódem,
design/runtime rizika a nice-to-have zlepšení.
```

## Co agent potřebuje

Agent se má nejdřív opřít o přiložené podklady a existující case metadata.
Čím konkrétnější vstup dostane, tím méně se ale bude muset doptávat. Nejvíc
pomáhá:

- oficiální zadání nebo jeho věrné shrnutí,
- aktuální PDF práce; odevzdané PDF je autoritativní renderovaná verze,
- zdrojový zip nebo LaTeX/Overleaf export, pokud je užitečný pro diff a hledání,
- kód, repo nebo PR, pokud práce obsahuje implementaci,
- starší feedback a informace, co se od minule změnilo,
- oponentský posudek k práci, kterou jste vedli, pokud má sloužit jako
  postmortem vstup pro budoucí zlepšení supervisor workflow,
- vaše neveřejné poznámky ke kontextu, aktivitě, samostatnosti a komunikaci,
- fáze práce: pracovní verze, předfinální verze, finální kontrola, posudek,
- požadovaný výstup,
- jazyk studentského feedbacku, pokud nemá být výchozí čeština,
- nestandardní deadline nebo reviewer profile, pokud neplynou z case.

U formálního posudku vedoucího agent z artefaktů spolehlivě nepozná aktivitu,
samostatnost, průběh konzultací, komunikaci, dokončování nebo neveřejný komentář
pro studenta. Tyto věci je potřeba dodat jako poznámky vedoucího.

## Co vznikne

Výstupy se ukládají do aktuálního roundu v ignorovaném case workspace, typicky
pod `cases/<case-id>/rounds/<round>/outputs/`. Agent má v závěru uvést přesnou
cestu. Běžné výstupy jsou například:

- `outputs/feedback_student.md` - studentská zpětná vazba,
- `outputs/feedback_student.pdf` - PDF schválené zpětné vazby, pokud je
  nainstalované Quarto; k přiložení slouží jeho kopie s datovaným jménem, např.
  `outputs/2026-10-13_Novak_BP_zpetna-vazba.pdf`,
- `outputs/vedouci_posudek_revidovany.md` - revidovaný návrh posudku vedoucího,
- `outputs/oponent_podklady_revidovane.md` - revidované interní podklady
  oponenta,
- `outputs/oponent_posudek_navrh.md` - čistý návrh oponentského posudku pro IS,
- `outputs/feedback_k_posudku.md` - review návrhu posudku,
- `outputs/revision_diff.md`, `outputs/code_consistency.md`,
  `outputs/code_quality_review.md`, `outputs/literature_citation_review.md`,
  `outputs/figure_media_review.md`, `outputs/typography_formal_review.md` a
  `outputs/theses_similarity_review.md` - interní evidence podle potřeby roundu.

Odesílatelné výstupy nejsou hotové jen tím, že vznikly. Pro finální použití
mají projít nezávislou review smyčkou; technické záznamy o review zůstávají v
ignorovaném `work/` workspace.

## Jak agent pracuje

Agent používá jeden case s historií roundů. U navazujících revizí má přečíst
předchozí feedback, rozlišit vyřešené, částečně vyřešené a stále platné body a
neopakovat staré připomínky mechanicky.

Když agentovi nadiktujete výsledek konzultace nebo poznámky k posudku vedoucího,
nejdřív si rychle připraví hrubý návrh a položí vám jednu dávku konkrétních
otázek k tomu, co z poznámek a case neplyne: třeba termín další konzultace, co
se probíralo a co ne, co student od minule skutečně udělal nebo jaký tón
chcete. Na nic, co už v podkladech je, se neptá. Reviewer agenty, review a
render spouští až po vašich odpovědích, které zapíše k podkladům roundu; co
nevíte, zůstane vedené jako neznámé.

U code-backed prací se mají pro supervisor feedback, posudky vedoucího a
oponentské podklady použít dvě oddělené kontroly: soulad textu s kódem a kvalita
implementace/designu. Pokud to z dostupných vstupů nejde, agent má omezení říct
explicitně.

Před generováním má agent spustit povinné readiness gate pro daný typ výstupu:
studentská zpětná vazba používá `check-supervisor-ready` a kontrolu nastavení
jazyka feedbacku, oponentské materiály `check-round-ready` nebo navazující
oponentní preflight a formální posudek vedoucího vlastní reportovou bránu. Pokud
gate selže, agent má zastavit a říct, co chybí. Podrobnější lifecycle roundu je
v [Operator Reference](docs/operator-reference.md).

Když konkrétní práce ukáže vzorec problému, který se pravděpodobně bude opakovat
i jinde, agent má nejdřív dokončit aktuální výstup a potom navrhnout, jestli se
má lesson promítnout do workflow dokumentace, skillu, šablony nebo TODO.

## Když chcete diagnostiku

Skripty jsou hlavně guardy pro agenta, ne běžný uživatelský interface. Můžete
napsat například:

```text
Spusť readiness a privacy kontroly pro aktuální case a řekni mi, co chybí.
```

V Linux/dev checkoutu se v dokumentaci používají tvary `scripts/<tool>` jako
logické názvy workflow příkazů. Na Windows nespouštějte ani neklikejte bezpříponové
`scripts/<tool>` soubory; nejdřív se balí workflow nástroje a pak se používají
launchery `dist\workflow-tools\bin\<tool>.cmd` nebo
`.\dist\workflow-tools\bin\<tool>.ps1`, například
`dist\workflow-tools\bin\init-review-manifest.cmd` nebo
`.\dist\workflow-tools\bin\init-review-manifest.ps1`. Detaily jsou v
[Workflow Command Surface](docs/workflow-command-surface.md).

## Další reference

- [Operator Reference](docs/operator-reference.md) - podrobnější mapy výstupů,
  povinných gate, reportových flow, diagnostiky a méně častých workflow
  situací.
- [Workflow Command Surface](docs/workflow-command-surface.md) - přesný kontrakt
  helperů, balení a Windows launcherů.
- [Agent Scheduling](docs/agent-scheduling.md) a
  [Agent Profile Matrix](docs/agent-profile-matrix.md) - role agentů,
  review oddělení a validační pravidla.
- [PDF Detail Layer](docs/pdf-detail-layer.md) - volitelná detailní práce s PDF,
  obrázky a layoutem.
- [Local RAG Usage](docs/local-rag-usage.md) - volitelný doplněk správce pro
  sémantické dohledání v Markdown dokumentaci, plánech, skills a case výstupech;
  pro běžnou práci s workflow není potřeba.
- [Optional Connectors](docs/optional-connectors.md) - volitelné
  napojení na Google Drive, Kalendář a Figmu: agent si sám stáhne pracovní
  dokument studenta, zjistí termíny konzultací a přečte návrh ve Figmě.
- [Profiles](profiles/README.md) - reviewer profily a soukromé lokální
  preference.
- [Maintainer Reference](docs/maintainer-reference.md) - údržba workflow
  dokumentace, plánů, soukromí a developer hygiene.

## Licence

MIT, viz [LICENSE](LICENSE).
