# Operator Reference

Tato stránka doplňuje hlavní `README.md`. Je určená pro situace, kdy už víte,
že chcete použít workflow, a potřebujete detailnější mapu výstupů, rolí nebo
diagnostiky. Nový vedoucí nebo oponent by měl začít v root `README.md`.

## Konverzační model

Primární rozhraní je chat s agentem. Prompt nemusí mít pevný formát: stačí říct,
jakou práci chcete zpracovat, jaký výstup očekáváte a kde jsou podklady. Agent
má rozlišit, jestli jde o průzkumnou otázku, pracovní draft, nebo finální
výstup vyžadující agentní review.

Požadavek na finální studentskou zpětnou vazbu, posudek, oponentské podklady nebo samostatnou interní evidenci zahrnuje potřebné role agentů a nezávislou kontrolu. Samostatný souhlas s použitím agentů není potřeba. Případné omezení delegování uveďte přímo; chybějící povinné review pak nelze vydávat za hotové.

## Local RAG

Local RAG je volitelné prostředí správce, ne součást operátorského workflow.
Pro práci s workflow ho nepotřebujete; bez něj agent hledá přes `rg` a přímé
čtení souborů. Pokud je k dispozici sdílený lokální index přes MCP, slouží jen
jako discovery vrstva pro rychlou orientaci v Markdown dokumentaci, plánech,
skills, profilech, case poznámkách a generated Markdown výstupech. Hledá jen
sémanticky; přesná ID, cesty a názvy hledejte přes `rg`. Není to evidence source pro posudek ani náhrada
za workflow kontroly; agent musí po nalezení kandidátního místa otevřít
autoritativní artefakt a citovat jeho cestu, sekci, stránku nebo řádek.
Databáze, model cache a retrieved private chunks musí zůstat mimo tracked
repozitář.

Kdo lokální index provozuje, nesmí do něj dávat celý adresář `cases/`. Case
data se indexují jen přes allowlistované zrcadlo `cases/_rag/`, které obnovuje
`scripts/refresh-rag-case-mirror`. Do RAG patří case metadata, `notes/`, `outputs/`, přímé
Markdown vstupy typu předchozí feedback, kurátorovaná GitHub intake shrnutí,
reviewer profily a operator-authored work summaries. Do RAG nepatří připravené
submitted-code workspaces, zejména `cases/**/work/code/**` a
`cases/**/work/submission_bundle/**`, raw GitHub intake diffy, patche, komentáře
nebo logy pod `inputs/github/**`, rozbalené odevzdané zdroje ve vnořených
`inputs/**` adresářích, `extracted/**` text práce ani jejich
vendor/dependency/build/cache dokumentace. Podrobnosti jsou v
`docs/local-rag-usage.md`.

`BASE_DIRS` (kořeny indexu) je konfigurace stroje, ne file-level allowlist;
hranici pro case data tvoří allowlist zrcadla. Ingest, sync a mazání v indexu
jsou věc operátora indexu, nikdy agenta.

Typický přínos je triage při širokých historických dotazech: když by přesné
vyhledání v Markdownu našlo desítky plánů, docs nebo skills, RAG má nejdřív
zúžit kandidáty na několik pravděpodobných zdrojů a teprve ty agent otevře
přímo.

## Case Layout

Lokální case workspace má tento tvar:

```text
cases/<case-id>/
  case.md
  current-round.txt
  rounds/
    <timestamp>-<label>/
      notes/
      inputs/
      extracted/
      work/
      outputs/
```

`cases/` je ignorované gitem. Vstupy zůstávají v `inputs/`, extrahovaný text v
`extracted/`, pracovní evidence a manifesty ve `work/` a lidsky čitelné výstupy
v `outputs/`.

Odevzdané PDF je autoritativní renderovaná verze práce. LaTeX/Overleaf zdroje
jsou pomocná vrstva pro diff, search a přesné evidence anchors. Agent nemá
LaTeX běžně kompilovat, pokud výslovně nechcete build diagnostiku nebo není
k dispozici renderované PDF.

## Další Prompt Příklady

### Jen Import A Příprava Kontextu

```text
Zatím jen založ case a importuj vstupy. Neprodukuj finální feedback. Vyplň
poznámky k zadání, rozbal kód pod work/code a řekni mi, co ještě chybí pro
studentskou zpětnou vazbu od vedoucího.
```

### Finální Kontrola Před Odevzdáním

```text
Pro aktuální round udělej finální kontrolu před odevzdáním. Priorita:
splnění zadání, technická pravdivost, chybějící soubory, výsledky,
README/reprodukovatelnost a obhajitelnost. Nálezy z review oprav ve
feedbacku.
```

### Revizní Diff

```text
Porovnej aktuální round s předchozí verzí práce. Zaměř se na to, co z minulé
zpětné vazby bylo vyřešeno, co zůstává a co je nové riziko.
```

Pokud operátor říká, že student doplnil nebo změnil aktuální materiály, agent
má před draftingem ověřit, že case obsahuje odpovídající novější PDF, source zip
nebo code artefakt. Když nejnovější podklady v case tomu neodpovídají, má si
nové materiály vyžádat nebo review jasně označit jako provizorní.

### Kód Nebo PR Na GitHubu

```text
Student pracoval formou příspěvku do upstream projektu.
Upstream repo: https://github.com/owner/project
PR: https://github.com/owner/project/pull/123
GitHub login studenta: <login>
Nejdřív udělej GitHub code intake: metadata PR, diff, komentáře, review a CI
stav. Potom použij jen ověřené závěry pro soulad textu s kódem a code-quality
review.
```

Pokud neznáte přesný seznam PR, uveďte upstream repo a autorův GitHub login.
Agent může použít read-only vyhledání PR podle autora a výsledek uložit jako
zmrazenou evidenci v case workspace.

Pokud je k dispozici submitted archive i GitHub zdroj, submitted archive je
autoritativní odevzdávka, pokud case nebo round notes výslovně neříkají, že
GitHub snapshot je odevzdaný zdroj. Pokud tyto dvě vrstvy nebyly porovnané, musí
to downstream review nést jako omezení.

#### Deklarace Zdroje Kódu V Rané Fázi

V rané fázi ještě odevzdaný archiv neexistuje a kód žije jen v živém
repozitáři. Takový round o kódu sám od sebe neřekne nic: žádná evidence
netriggeruje roli, takže nevznikne ani next action, ani omezení.
`review-round-start --profile <workflow-profile> --code-source github <case-id>
[round-id]` to zapíše do `work/review_run_trace.json` a materiality z toho udělá
požadovanou next action pro GitHub intake. Deklarace platí pro každý profil, ne
jen pro zpětnou vazbu vedoucího. Na už rozjetém roundu ji lze doplnit přes
`prepare-review-round --code-source github`; `review-round-start` se pro to
znovu pouštět nemá, protože trace přestavuje z aktuálního volání a round
rozjetý s bundle/PDF přepínači by o svůj materiálový pohled přišel.
`--code-source auto` deklaraci odvolá. Pokud round startoval s `--github-url`,
deklarace vznikne sama - je to totéž tvrzení a intake si ten přepínač i sám
naplánuje.

Je to vynucení, ne nápověda: dokud nevznikne `outputs/github_code_intake.md`
nebo se nepřijme typované omezení se scope `github_intake`, wave gate i closeout
round zablokují. Na deklaraci se proto nesahá u pozdního roundu, kde je
odevzdaný archiv autoritativní. Živý ref je navíc pohyblivý cíl, ne odevzdaný
artefakt - `import-github-code` si vybraný ref zaznamená a nese k tomu omezení.
Omezení odpadá jen u commitu: `--commit <sha>` pro jeden repozitář, nebo
`--repo OWNER/REPO@SHA` pro každý z více repozitářů v jednom běhu.

`case-doctor` deklaraci ukazuje v sekci Code Evidence a hlásí, dokud chybí
`outputs/github_code_intake.md`. Samotný `prepare-code-workspace` kód z
repozitáře nestahuje; kopíruje jen to, co je v `inputs/`. Když nepřipraví nic,
řekne to a odkáže na `import-github-code` místo aby skončil bez dalšího kroku.
Po intake ho ale stojí za to spustit: doplní `work/serena_roots.json` a
`work/code_workspace.md`, tedy inventář, ze kterého kódové review vychází.
Kódové role samotné už na něj nečekají - checkout pod `work/code` je evidence
sám o sobě. Pozor na `--refresh`: přepíše celý `work/code` a naklonovaný
checkout tím smaže.

## Výstupy

Nejběžnější výstupy:

- `outputs/feedback_student.md` - studentská zpětná vazba,
- `outputs/feedback_student.pdf` - PDF té zpětné vazby, vzniká jen ze
  schválené verze (viz níže); vedle něj stejná kopie s datovaným jménem k
  odeslání, například `outputs/2026-10-13_Novak_BP_zpetna-vazba.pdf`,
- `work/feedback_student_draft.md` - pracovní draft před nezávislým review,
- `outputs/revision_diff.md` - rozdíl proti předchozí verzi,
- `outputs/github_code_intake.md` - interní evidence GitHub repo/PR importu,
- `outputs/code_consistency.md` - interní kontrola souladu textu a kódu,
- `outputs/code_quality_review.md` - interní code-quality/design review,
- `outputs/literature_citation_review.md` - interní kontrola literatury a
  citací; přečtené články se ukládají do sdílené knihovny `cases/_literature/`
  (viz `cases/README.md`), placené PDF můžete poslat v chatu nebo vložit do
  adresáře zdroje jako `paper.pdf`,
- `outputs/figure_media_review.md` - interní kontrola obrázků, tabulek,
  screenshotů, grafů a jejich změn mezi revizemi,
- `outputs/typography_formal_review.md` - interní pozdní kontrola typografie a
  formální stránky podle jazyka práce,
- `outputs/theses_similarity_review.md` - interní review Theses.cz reportu,
- `outputs/vedouci_posudek_revidovany.md` - revidovaný draft posudku vedoucího,
- `outputs/oponent_podklady_revidovane.md` - revidované oponentské podklady,
- `outputs/oponent_posudek_navrh.md` - čistý návrh oponentského posudku pro IS,
- `outputs/feedback_k_posudku.md` - review návrhu posudku.

Důležité interní sidecary ve `work/`:

- `work/review_manifest.json` - manifest vstupů, výstupů, helper checků,
  role agentů, review stavu, hashů a omezení,
- `work/agent_coverage.json` - coverage povinných agentních rolí,
- `work/review_run_trace.json` - round-start, role-plan, role-wave, synthesis,
  independent-review, operator-delta a closeout stopa,
- `work/operation_log.jsonl` - append-only provozní log nestandardních kroků,
  selhání, přeskočení, ručních fallbacků a kalibračních rozhodnutí,
- `work/reviews/*_review.json` - hash-bound approval záznamy pro finální nebo
  standalone evidenční použití,
- `work/review_deltas/*.json` - post-review opravy, námitky a typované výjimky,
- `work/quantitative_claims.json` - strukturované kvantitativní/result claimy,
  jednotky, baseline, praktický kontext a reprodukovatelnost,
- `work/theses_similarity/intake.json` a
  `work/theses_similarity/assessment.json` - import a kontextové posouzení
  Theses.cz reportu,
- `work/figure_media/visual_inventory.jsonl` - znovupoužitelný inventář
  vizuálních prvků,
- `work/code_reproducibility.json` - statická klasifikace reprodukovatelnosti
  kódového podkladu.

Studentský feedback, formální posudek vedoucího, oponentské materiály a návrh
oponentského posudku musí projít nezávislou review smyčkou. Po materiální úpravě
se výstup znovu bere jako draft a potřebuje nové review nebo strukturovanou
review deltu podle profilu.

### PDF Pro Studenta

```bash
scripts/render-feedback <case-id> [round-id]
scripts/render-feedback --draft <case-id> [round-id]
```

`render-feedback` vysází schválený `outputs/feedback_student.md` do A4 PDF
`outputs/feedback_student.pdf` a vedle něj uloží jeho kopii s datovaným jménem,
kterou přiložíte k e-mailu nebo zprávě (viz níže).
Markdown zůstává zdrojem pravdy a příkaz ho nemění; agent PDF vytvoří po
úspěšném closeoutu, ale nic neodesílá.

- Vysází jen verzi, kterou kryje platné schválení v
  `work/reviews/supervisor_feedback_review.json` včetně review manifestu, tedy
  stejná brána jako u `confirm-supervisor-report`. Jinak skončí chybou.
- Když schválení současný Markdown nekryje, smaže staré
  `outputs/feedback_student.pdf` i jeho datovanou kopii, a to samé udělá před každým schváleným
  vysázením. PDF ve `outputs/` tak vždy odpovídá schválené verzi. Když je PDF
  otevřené v prohlížeči a nejde smazat, příkaz to ohlásí; zavřete ho a spusťte
  příkaz znovu.
- `--draft` vysází i neschválenou verzi do `work/feedback_student_preview.pdf`
  s viditelným razítkem NÁVRH/DRAFT. Je to jen náhled pro vás, ne pro studenta.
- Potřebuje [Quarto](https://quarto.org) 1.10.18 nebo novější (obsahuje Typst,
  LaTeX není potřeba). Quarto je volitelné: bez něj posíláte Markdown jako dřív a
  `scripts/check-tooling` ho hlásí jako volitelný nástroj. Písmo je přibalené, na
  stroji nemusí být nainstalované.
- Na Windows použijte `dist\workflow-tools\bin\render-feedback.cmd` nebo
  `.ps1` po zabalení nástrojů (viz Diagnostika níže).
- Vedle `outputs/feedback_student.pdf` vznikne stejná kopie se jménem pro
  studenta, `<datum>_<příjmení>_<BP|DP>_zpetna-vazba.pdf` (anglicky `feedback`),
  například `2026-10-13_Novak_BP_zpetna-vazba.pdf`. Tu přikládejte. Datum je
  z řádku `Datum kontroly:` ve zpětné vazbě, příjmení je poslední slovo pole
  `Student:` a typ práce pole `Work type:` z `case.md` (jen BP nebo DP, jinak se
  vynechá); jméno je bez diakritiky a mezer. Každou smazanou kopii příkaz vypíše. Kopie se maže a obnovuje spolu s PDF, takže ve `outputs/` je vždy
  jen ta aktuální. Bez čitelného data příkaz skončí chybou.
- Každé vysázení se zapíše do `work/operation_log.jsonl` s hashem zdroje, hashem
  PDF a verzí Quarta.

Vysázení není odeslání. Když PDF studentovi pošlete, zapište to:

```bash
scripts/mark-sent <case-id> [round-id] [--date RRRR-MM-DD] [--channel email]
scripts/mark-sent <case-id> [round-id] --pdf-sha256 <hash>      # když jste po odeslání sázeli znovu
scripts/mark-sent <case-id> [round-id] --artifact outputs/<soubor.pdf>
scripts/mark-sent <case-id> [round-id] --withheld "<proč se nic neposílá>"
```

Bez voleb příkaz označí jediné finální vysázení roundu, které ještě nemá záznam;
když jich je víc, vypíše jejich hashe a nechá vás vybrat. Záznam jde do
`work/operation_log.jsonl` a váže se k hashi PDF, takže pozdější přesázení ho
nepřepíše. `--withheld` zapíše rozhodnutí nic neposílat i bez PDF; spolu s `--pdf-sha256` označí konkrétní vysázení jako záměrně neodeslané. `case-doctor`
v sekci Student Delivery ukazuje stav všech roundů případu a index předchozích
zpětných vazeb u každé uvádí, zda ji student dostal; rounds z doby před tímto
příkazem mají stav „not recorded“, tedy neznámý.

### PDF Úvodního Podkladu

```bash
scripts/render-brief <topic-case-id> <variant>
scripts/render-brief --draft <topic-case-id> <variant>
```

Úvodní podklad má jedinou cestu, i když zadání už je vypsané v IS: takové
zadání se převezme do topic case (viz `docs/assignment-authoring.md`, sekce
`## Adopting An Issued Assignment`) a brief vzniká, schvaluje se a sází stejně.

`render-brief` vysází schválený úvodní podklad tématu
`outputs/student_brief_<variant>.md` z topic case do A4 PDF
`outputs/student_brief_<variant>.pdf` se stejnou šablonou a písmem jako PDF se
zpětnou vazbou. Markdown se nemění; nadpis a sekce podkladu se jen srovnají pod
hlavičku s typem práce, oficiálním názvem z `outputs/assignment_formal_<variant>.md`
(pole `Název:`/`Title:`) a datem vysázení. Všechno vytištěné tedy kryje schválení
bundlu; pole `Topic:` z `case.md` se netiskne.

- Bránou je schválení bundlu varianty, tedy totéž, co kontroluje
  `scripts/check-assignment-bundle <topic-case-id> <variant>`. Bez něj příkaz
  skončí chybou a smaže staré `outputs/student_brief_<variant>.pdf`; před každým
  schváleným vysázením ho smaže také, takže neúspěšné vysázení nenechá starou
  verzi.
- `--draft` vysází i neschválený podklad do
  `work/student_brief_<variant>_preview.pdf` s razítkem NÁVRH/DRAFT. PDF ve
  `outputs/` nechá jen tehdy, když vzniklo pod právě platným schválením.
- Topic case nemá operation log, proto se každé schválené vysázení zapíše do
  `work/student_brief_<variant>_pdf.json` (hash záznamu o schválení, hash PDF,
  verze Quarta). Po znovuschválení upraveného podkladu spusťte příkaz znovu; dokud
  to neuděláte, PDF ve `outputs/` odpovídá předchozí verzi.
- Vedle PDF vznikne stejná kopie k předání,
  `outputs/<datum>_<příjmení>_<BP|DP>_podklad-k-tematu.pdf` (anglicky
  `topic-brief`) s datem vysázení. Dokud pole `Student:` v `case.md` topic case
  není vyplněné, stojí místo příjmení ID případu. Kopie se maže a obnovuje
  spolu s PDF své varianty.
- Vysázení není odeslání: o předání studentovi a o `promote-assignment --issued`
  rozhodujete vy. Quarto a launchery na Windows platí stejně jako výše.

## Kontrola Zadání Exportovaného Z IS

```bash
scripts/check-assignment-export <pdf>... [--language cs|en] [--allow-empty-semestral]
```

Vedoucí ústavu schvaluje zadání tak, jak ho IS vytiskne, a Markdown v topic
case neukáže, jak je zadání v IS uložené. Po zápisu do IS proto zadání
exportujte do PDF, uložte ho do `inputs/` case (například
`inputs/is_export_<datum>/`) a pusťte tento příkaz. Postup zápisu je
v `templates/assignment-formal.md`, pravidla v `docs/assignment-authoring.md`,
sekce `## Filing In FIT IS`.

- Selže, když má zadání víc než jednu stranu, když záhlaví není zadání z FIT IS
  nebo je v jiném jazyce než `--language`, když chybí název, když body nejsou
  číslovaný seznam (číslo na okraji u labelu, číslo samotné na řádku s textem
  pod ním, řádky neodsazené pod text bodu, číslování neplynulé od 1), když
  literatura není seznam s odrážkami, když položka nese ještě vlastní vepsanou
  značku (`1. 1. …`, `• - …`, tedy vložený Markdown i s čísly a potom tlačítko
  seznamu) a když chybí semestrální požadavek.
- Bez `--language` příkaz napíše, že jazyk zadání s jazykem práce neporovnal.
- `--allow-empty-semestral` použijte jen pro studenta, který první semestr
  splnil už v minulém akademickém roce, a jen s jeho exportem: platí pro všechna
  PDF v jednom spuštění. Každé takto přijaté prázdné pole příkaz vypíše jako
  `NOTE`.
- Formulace nečte: název bez hodnoticích přívlastků, úplnost a aktuálnost
  literatury a to, že se stejné zadání nedává dvakrát, posuzuje review zadání.
  Zaškrtnutí `Zobrazit studentům` v exportu vidět není; příkaz na něj jen
  upozorní.
- Chybu opravte v IS a zadání exportujte znovu. Na Windows použijte
  `dist\workflow-tools\bin\check-assignment-export.cmd` nebo `.ps1` po
  zabalení nástrojů (viz Diagnostika níže).

## Povinné Gate Před Generováním

Před studentskou zpětnou vazbou od vedoucího agent spouští
`check-supervisor-ready <case-id> [round-id]`. Před začátkem každé sezóny musí
mít `config/supervisor-deadlines.tsv` řádky pro nový akademický rok se všemi
sloupci; bez nich brána selže a prázdný `recommended_finish` tiše přesune
kalibraci na pozdější oficiální termín. Brána ověřuje zadání, deadline
kontext a reviewer profile. Před draftingem má také ověřit konfiguraci jazyka
feedbacku přes `check-feedback-language --config-only <case-id> [round-id]`.
Když některá brána selže, agent nemá psát sendable feedback a má si vyžádat
chybějící vstupy.

Před oponentskými podklady agent spouští `check-round-ready <case-id>
[round-id]` a podle kontextu navazující `opponent-preflight`. Tyto kontroly
nejsou jen diagnostika: určují, jestli je možné spustit role agenty bez
zamlčených materiálních omezení.

`case-doctor <case-id> [round-id]` zůstává read-only snapshot. Pomáhá se
zorientovat, ale nenahrazuje workflow gates ani finální closeout.

### Čtenářský Průchod Vedoucího

Když si vedoucí sám přečte práci a nadiktuje k tomu poznámky, jejich místem je
`notes/supervisor-reading-pass.md` v aktuálním roundu, vytvořený z
`templates/supervisor-reading-pass-intake.md`. Soubor je nepovinný: round bez
něj je platný a `check-supervisor-ready` na jeho absenci neselže. Když ale
existuje, `check-supervisor-reading-pass <case-id> [round-id]` je součástí té
brány a kontroluje jeho strukturu.

Každé pozorování stojí pod vlastním nadpisem v sekci `## Poznamky` a nese tři
pole: `Pozorovani:`, `Evidence:` a `Routing:`. `Evidence:` pojmenuje kapitolu,
sekci, stranu, soubor, obrázek nebo tabulku; dokud pozorování ukotvené není,
patří tam token `neoverovano` a takový záznam musí mít routing `verify_first`
nebo `discard`.

Routing je pro agenta závazný a studentovi smí jít jen `student_feedback`.
`verify_first` znamená "takhle to poslat nelze": agent ho může použít teprve
tehdy, když tvrzení ověří proti autoritativnímu artefaktu, doplní kotvu do
`Evidence:` a přepíše `Routing:` na `student_feedback` přímo v průchodu. Ověření
se tak zapíše do roundu, místo aby zůstalo v draftu. `internal_only` a `discard`
do studentského výstupu nejdou nikdy.

Když se průchod během roundu upravuje a `work/current_evidence_snapshot.json` už
ho hashuje, je potřeba po editaci spustit `refresh-round-hashes <case-id>
[round-id]`, jinak closeout spadne na zastaralém support hashi. Cesta k souboru
ani jeho formulace se do studentského výstupu nekopírují -
`check-feedback-output` interní odkaz odmítne.

## Druh Roundu A Import Vstupů

Round se scaffolduje podle druhu, ne do zásoby. Druh je stejné id jako workflow
profil: `supervisor_feedback`, `supervisor_report`, `opponent_review`,
`opponent_materials`, `opponent_report_review`. `import-round --kind <druh>`
(přepínač nepatří mezi cesty ke vstupům, protože ty jsou variadický pozicionál;
před nimi i za nimi funguje) nakopíruje jen ty notes šablony, které druh
používá: každý dostane `round-notes.md` a
`assignment.md`, feedback navíc `supervisor-intake.md`, posudek vedoucího
`supervisor-report-operator-input.md`, oponentské druhy `opponent-intake.md` a
report-review k tomu `opponent-report-review-intake.md`. Bez `--kind` round
dostane to, co dostávaly rounds dřív, a příkaz vypíše, co by deklarovaný druh
vynechal.

Zadání patří k práci, ne k jednomu roundu, ale každá brána i každý packet ho
čte z roundu, ve kterém pracuje. Další round téhož case proto `import-round`
nescaffolduje z prázdné šablony: převezme `notes/assignment.md` z nejnovějšího
dřívějšího roundu (z těch, které se řadí před nový časový id; ručně pojmenovaný
round se za nejnovější nepovažuje), jehož `## Formal Assignment Text Or Summary` nebo `## Private
Assignment Notes For Student` má obsah, a s ním soubory, na které ty poznámky
ukazují: záznam z řádku `Assignment source record:` od `promote-assignment` a
cesty pod `inputs/`, `extracted/` a `work/assignment_source/`, které dvě formální
sekce uvádějí v backtickách, jako cíl odkazu nebo jako odrážku obsahující jen
cestu (cesta v běžné větě se nepočítá). S převzatým PDF jde jeho extrakt i
sidecar `.pdf-extract.json`. Převzaté poznámky na řádku `Assignment carried from:`
jmenují zdrojový round a sha256 zdrojového souboru, převzaté vstupy mají v
`work/input_provenance.json` roli `carried_assignment` a převzetí je v
`work/operation_log.jsonl` jako `carry-assignment`. Ručně se zadání mezi rounds
nekopíruje.

Převzaté vstupy jdou stejnou normalizací a deduplikací jako vstupy importu:
totéž zadání podané znovu se uloží jednou, pod cestou, kterou jmenují poznámky
(pod jiným jménem jen ve stejném adresáři a se stejnou příponou, jak deduplikuje
každý vstup); jméno, které normalizace změní, se v převzatých poznámkách
přepíše. Cestu, kterou poznámky jmenují a zdrojový round nemá, příkaz ohlásí a
nechá ji neobsazenou: vstup importu, který by na ni dopadl, stejně jako vstup
lišící se od převzatého artefaktu jen velikostí písmen, adresář přes převzatý
soubor nebo PDF, jehož extrakt by přepsal převzatý, příkaz odmítne. Odmítne i
převzetí z roundu, který je odkazem mimo case, z přesměrovaného `cases/` nebo z
poznámek, které nejsou v UTF-8, místo aby tiše sáhl po starším roundu.

Změnilo-li se zadání, `import-round --no-carry-assignment` dá roundu prázdnou
šablonu (nebo nové zadání přijde přes `promote-assignment --replace`).
`bootstrap-case` na existujícím case převzaté zadání nechá, pokud nedostane
`--assignment-pdf`, `--assignment-summary(-file)` ani
`--private-assignment-notes(-file)`,
vypíše, co `import-round` převzal, a své vstupy s převzatými sladí stejně
(záznamy v provenance zůstanou); s těmi přepínači round založí bez převzetí a
vyplní zadání z nich, jako u nového case.

`bootstrap-case` druh odvodí z módu (`supervisor` -> `supervisor_feedback`,
`opponent` -> `opponent_materials`) a `--round-kind` ho přepíše; podle druhu se
pak volí i vyplňovaná intake a readiness brána. Čtenářský průchod vedoucího
zůstává na vyžádání, protože je nepovinný - na rozdíl od operátorského vstupu k
posudku, který posudkový round potřebuje.

Vstupy se při importu normalizují a deduplikují. Uložené jméno je
deterministické a uložitelné na Windows: percent-escape se dekóduje striktně
(nerozluštitelný escape zůstane doslovně, aby se text neztratil), NFC se
aplikuje po dekódování, `(1)` z opakovaného downloadu zmizí, nebezpečné znaky se
nahradí, vyhrazená jména jako `CON` dostanou příponu a koncové tečky se
odstraní. Stejný obsah se ukládá jednou, ale **každý deklarovaný vstup zůstává
zaznamenaný včetně své role** - stejné PDF jako práce i jako zadání jsou dva
vstupy, ne jeden.

`work/input_provenance.json` říká, kam který originál šel: role, původní jméno,
uložená cesta, sha256, velikost a příznak deduplikace. Adresářové vstupy se do
záznamu dostanou taky, ale bez hashe - hashování stromů do tohoto slice nepatří. Záznam se validuje proti
disku, takže vymyšlený hash, chybějící soubor nebo cesta mimo round selžou.
`case-doctor` to vypisuje v sekci Input Provenance.

### Pracovní Dokument Studenta

Sdílený pracovní dokument (Google Doc stažený jako `.docx`, aby zůstaly obrázky a
komentáře) se do roundu dostává jedním příkazem:

```bash
scripts/import-working-doc <case-id> <soubor.docx> [round-id] [--date RRRR-MM-DD]
scripts/import-working-doc <case-id> <soubor.docx> --previous rounds/<round>/inputs/<starší>.docx
```

Uloží ho jako `inputs/working-doc-<datum>.docx` (druhá verze téhož dne dostane
`-2`) a zapíše ho do `work/input_provenance.json` s rolí `working_document`. Do
`extracted/` napíše text s nadpisy, seznamy, tabulkami a odkazy, komentáře i s
odpověďmi a textem, ke kterému se vážou, obrázky (jen u nejnovějšího importu v
roundu, protože obrázky v `extracted/` se počítají jako media evidence) a
strukturální porovnání s předchozím importem v případu podle nadpisů, komentářů a
obsahu obrázků. Odvozené soubory zůstávají v `extracted/`, kterou zrcadlo lokálního
RAG nekopíruje. `--previous` jednou pojmenuje verzi uloženou dřív, než příkaz
existoval. Import se staví bokem a publikuje naráz, takže přerušený běh stačí
pustit znovu: zámek po skončeném procesu se uvolní sám (na Windows po 15
minutách) a zbytky přerušeného běhu se uklidí. Opětovný import starší verze ji
neudělá nejnovější: předchozí i nejnovější verze se určují podle pořadí záznamů,
ne podle pořadí spuštění.

Pro `review-round-start` je dokument materiál roundu:
`--working-doc inputs/working-doc-<datum>.docx`.

## Round Lifecycle

Normální agentní workflow nejde přímo od readiness checku k syntéze. Sdílená
kostra je:

1. `review-round-start --profile <workflow-profile> <case-id> [round-id]`
   zaregistruje aktuální materiály, obnoví evidence snapshot a zapíše
   `work/review_run_trace.json`. U zpětné vazby vedoucího deklarujte fázi práce
   přes `--review-phase early|non_final|final`; uloží se do trace jako
   `review_phase` a `prepare-review-round` ji předá materiality refreshi.
   Fáze se nikdy neodvozuje z obsahu roundu: bez deklarace platí `non_final` a
   opakované spuštění bez příznaku deklaraci nesmaže. V `early` fázi se odkládá
   typografie, literatura a figure/media review, i když jejich evidence existuje;
   odklad ustoupí artefaktu, který už v roundu je, a přímému
   `check-review-materiality --request-role <role>`; ten příznak ale nemá
   `review-round-start` ani `prepare-review-round`, takže platí jen pro to jedno
   spuštění a další refresh ho přepíše.
   Obě code role se neodkládají nikdy, protože je vyžaduje code-bearing kontrakt.
   Když některý starší round v case nese hotovou syntézu, materiality navíc označí
   `revision_diff` — je to jen upozornění, žádná brána, a řazení roundů je
   lexikální, takže case s netimestampovanými id se může řadit jinak než
   chronologicky. Příznak platí jen pro `supervisor_feedback`; oponentní a reportové
   profily jsou vždy finální a příznak odmítnou. U `supervisor_feedback` respektuje
   deklarovanou fázi i closeout; ostatní profily tam běží na `final`.

   Deklarovaná `early` fáze mění i tvar studentské zpětné vazby: místo dvanácti
   sekcí se píše šest a ostatní se vynechají, ne vyplní prázdnou větou; iterační
   sekce se vracejí, jakmile existuje předchozí round. `check-feedback-language`
   vynucuje tu podmnožinu sekcí a `check-feedback-output` k tomu strop pěti priorit
   a nejvýš dvou P0. Bez deklarace fáze zůstává povinný plný tvar. Že se sekce
   vynechá místo vyplnění prázdnou větou, kontroluje review role, ne checker.
2. `prepare-review-round --profile <workflow-profile> <case-id> [round-id]`
   připraví role packets a `work/review_role_plan.json`. Pro round, jehož trace
   je starší než pole `review_phase`, lze fázi předat přes `--phase`.
3. Parent agent spustí autorizované role agenty podle plánu a po hlavních
   vlnách použije příslušné `check-review-wave` gate.
4. Po syntéze a nezávislém review se workflow zavře přes
   `review-round-closeout --profile <workflow-profile> <case-id> [round-id]`
   nebo přes profilový closeout, který z něj vychází.

Přímé packet příkazy jako `prepare-opponent-packets` nebo
`prepare-supervisor-packets` jsou nižší helper vrstva. Nemají nahrazovat
`prepare-review-round`, pokud workflow skill nebo plán výslovně neříká jinak.

## Posudek Vedoucího

Formální posudek vedoucího má vlastní reportovou cestu. Nestačí jen napsat
Markdown draft.

1. Agent ověří `check-supervisor-report-ready <case-id> [round-id]`, včetně
   reportového vstupu vedoucího.
2. Připraví role packets a přitom obnoví current evidence a materiality pro `supervisor_report`; samostatné potvrzení použití agentů není potřeba.
3. Parent agent vytvoří `work/supervisor_report_trace.json` a pracovní draft.
4. Jiný autorizovaný agent provede nezávislé review posudku.
5. Před IS se obnoví manifest, potvrdí známka/body/oficiální text a neveřejný
   komentář a workflow se zavře přes `supervisor-report-closeout`.

Neprůkazný předchozí feedback nemá nahrazovat vstup vedoucího k aktivitě,
samostatnosti, komunikaci, konzultacím, dokončování nebo neveřejnému komentáři.

## Role A Review Smyčky

Pro větší práci se agentní review dělí podle rolí, typicky:

- text, struktura a splnění zadání,
- obrázky, tabulky, screenshoty, grafy, captiony a změny vizuální evidence,
- GitHub/PR intake, pokud je kód dostupný přes repo URL nebo upstream PR,
- soulad textu s kódem,
- kvalita kódu, design, runtime rizika a reprodukovatelnost,
- literatura a citace,
- pozdní typografie a formální stránka,
- Theses.cz report podobnosti,
- kvantitativní/result claimy,
- kalibrace evidence a tvrzení,
- syntéza do finálního Markdownu,
- nezávislé review finálního artefaktu.

Stabilní Codex agent role profily a jejich vazba na repo-local skilly jsou v
[Agent Profile Matrix](agent-profile-matrix.md). Paralelní review znamená
pokrytí rolí, ne neomezený počet živých agentů. Výchozí limit a wave sequencing
popisuje [Agent Scheduling](agent-scheduling.md).

Když je v roundu kód, supervisor feedback, formální posudek vedoucího a
oponentské podklady mají použít kontrolu souladu textu s kódem i kontrolu
kvality implementace. Pokud jedna z kontrol nejde provést, výstup má nést
konkrétní typed limitation.

## Specializované Evidence

GitHub/PR práce nejdřív potřebuje read-only GitHub intake. U upstream PR se
nehodnotí celý upstream projekt jako studentův výstup; baseline a rozsah práce
se posuzují podle PR diffů, commitů, testů, dokumentace, review diskuse, CI a
deklarovaného scope.

Kvantitativní, evaluační a výsledková tvrzení vyžadují sémantickou kontrolu
jednotek, škály, baseline, praktické velikosti efektu, reprodukovatelnosti a
přiměřenosti interpretace. Strukturovaný handoff vzniká přes
`thesis-quantitative-claims-review` do `work/quantitative_claims.json`.

Figure/media workflow vytváří interní inventář obrázků, tabulek, screenshotů,
grafů a jejich změn. Textový extract sám o sobě stačí na inventář a caption
claims; tvrzení o tom, co obrázek skutečně ukazuje, vyžaduje PDF detail/vision
kontrolu nebo source asset svázaný s renderovaným PDF. Volitelná vrstva je
popisaná v [PDF Detail Layer](pdf-detail-layer.md).

Theses.cz report podobnosti se importuje do ignorovaného case workspace a
posuzuje samostatně. Čistý nebo vysvětlený report se ve feedbacku ani posudku
standardně nezmiňuje. Podezřelé, nevysvětlené nebo institucionálně důležité
shody musí projít kontextovým review; procento podobnosti samo o sobě není
důkaz plagiátu.

## Diagnostika

Skripty jsou hlavně guardy pro agenta. Ručně je obvykle volat nemusíte. Typické
zadání v chatu:

```text
Spusť readiness a privacy kontroly pro aktuální case a řekni mi, co chybí.
```

Základní logické workflow příkazy:

```bash
scripts/case-doctor <case-id>
scripts/check-supervisor-ready <case-id>
scripts/check-round-ready <case-id>
scripts/opponent-preflight <case-id>
scripts/check-private
```

`case-doctor` je read-only snapshot. Ukáže aktivní round, readiness checky,
deadline kalibraci, vstupy, extracty, kód, výstupy, review manifest a předchozí
feedback. Nenahrazuje finální gate checky.

Časté finální kontroly:

```bash
scripts/check-feedback-output <case-id>
scripts/check-feedback-language <case-id>
scripts/check-opponent-materials <case-id>
scripts/check-opponent-report --mode canonical <case-id>
scripts/export-opponent-report <case-id>
scripts/check-opponent-report --mode clean <case-id>
scripts/check-code-consistency <case-id>
scripts/check-code-quality-review <case-id>
scripts/check-literature-citation-review <case-id>
scripts/check-revision-diff <case-id>
scripts/check-typography-formal <case-id>
scripts/check-theses-similarity-report <case-id>
scripts/init-review-manifest --run-checks <case-id>
scripts/check-agent-coverage <case-id>
scripts/check-review-manifest --require-complete <case-id>
```

Tvary `scripts/<tool>` jsou Linux/dev zkratka a zároveň logické názvy workflow
příkazů. Na Windows nejdřív zabalte nástroje přes
`scripts\package-workflow-tools.cmd` nebo `.\scripts\package-workflow-tools.ps1`
a potom používejte `dist\workflow-tools\bin\<tool>.cmd` nebo odpovídající
PowerShell launcher. Přesný command contract je v
[Workflow Command Surface](workflow-command-surface.md).

## Reviewer Profily A Jazyky

`case.md` typicky obsahuje:

```text
Thesis language: auto
Student feedback language: cs
Reviewer profile: default
```

Chybějící jazyk feedbacku znamená `cs`. `Thesis language` může být `cs`, `sk`,
`en` nebo `auto` a řídí kontroly textu práce, ne jazyk studentského feedbacku.
Slovenská práce se ve výstupu dál hlásí jako `sk`, ale typografická pravidla
sdílí česko-slovenskou rodinu kontrol.

Veřejný repozitář obsahuje jen `profiles/default.md`. Osobní preference patří
pod ignorované cesty:

```text
profiles/local/default.md
profiles/local/<profile-id>.md
```

Profily jsou preference, ne tvrdá workflow pravidla. Nemohou přepsat soukromí,
evidenční požadavky, readiness gate, jazyk výstupu ani povinnost říct, co nebylo
ověřeno. Podrobnosti jsou v [Profiles](../profiles/README.md).

## Podrobnější Workflow Reference

- [Opponent Review Workflow](opponent-review-workflow.md) - pořadí oponentské
  přípravy, role packetů, validátorů a closeoutu.
- [Workflow Command Surface](workflow-command-surface.md) - command categories,
  packaged launchers a Windows boundary.
- [Serena Code Navigation](serena-code-navigation.md) - práce s připravenými
  code roots a symbol-aware navigací.
- [Agent Scheduling](agent-scheduling.md) - role waves, handoff tvar a failure
  handling.
- [Agent Profile Matrix](agent-profile-matrix.md) - role profily, allowed writes
  a review separation.
