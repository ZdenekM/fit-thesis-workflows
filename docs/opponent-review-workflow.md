# Opponent Review Workflow

Tento dokument doplňuje chat-first postup v `README.md`. Popisuje, jak má agent
poskládat interní oponentské podklady z evidence, role-specific review a
closeout kontrol. Není to návod k ručnímu psaní finálního IS posudku.

`scripts/<tool>` v tomto dokumentu znamená logický workflow příkaz. Na Linux
checkoutu jsou POSIX wrappery v `scripts/` v pořádku; na Windows používejte po
zabalení workflow nástrojů odpovídající `.cmd` nebo `.ps1` launchery popsané
v `README.md`. Bezpříponové `scripts/<tool>` soubory na Windows nespouštějte
ani neotvírejte kliknutím; Windows je může zkusit otevřít jako dokument.

## Intake And Preflight

V optimalizovaném roundu začněte sdílenou deterministic hranicí:

```bash
scripts/review-round-start --profile opponent_materials <case-id> [round-id]
scripts/prepare-review-round --profile opponent_materials <case-id> [round-id]
```

První příkaz potvrdí aktuální materiály, import/extract/code workspace a zapíše
`work/review_run_trace.json`. Druhý příkaz připraví role packets a
`work/review_role_plan.json`; agenti se spawnují až podle tohoto plánu. Hodnota
`opponent_materials` je workflow/operator surface mapovaná na canonical
materiality profil `opponent_review`, ne Codex agent profile.

Pokud je mezi vstupy parent ZIP/bundle s více artefakty, předejte ho do
`review-round-start` jako `--submission-bundle inputs/<soubor>.zip`. Start roundu
pak nezůstane u metadat: zapíše `work/submission_bundle_inventory.*` a zároveň
rozbalí bundle v rámci nastavených bezpečnostních limitů do ignorovaného
`work/submission_bundle/` s manifestem
`work/submission_bundle_expansion.json`. U zadávacích bodů, které vyžadují
konkrétní artefakt, například dataset, evaluaci, video nebo zdrojové kódy,
musí syntéza vycházet z této rozbalené kopie. Až když rozbalený bundle neobsahuje
odpovídající anotace, splity, ground truth nebo raw výstupy, je fér formulovat
výhradu k doložení artefaktu; samotná velikost ZIPu není důvod pro kontrolu jen
z názvů souborů nebo částečného code subsetu. Pokud expansion manifest eviduje
vynechané nebo limitované položky, popište to jako omezení kontroly a nedělejte
z toho samo o sobě závěr o absenci artefaktu.

Nižší profilový preflight zůstává dostupný a používá se přímo nebo delegovaně
ze shared path:

```bash
scripts/opponent-preflight <case-id> [round-id]
```

Preflight tvrdě kontroluje opponent readiness, reviewer profil, tooling, lokální
code workspace a GitHub intake pro GitHub odkazy nalezené v round notes. Zároveň
spouští před-agentní evidence helpery, pokud mají v daném roundu relevantní
vstupy:

- `scripts/check-code-reproducibility` zapisuje
  `work/code_reproducibility.json`. Jde o statickou klasifikaci dostupného kódu,
  dependency souborů, entrypointů, README instrukcí a případné už dříve
  autorizované run evidence. Studentský kód nespouští.
Evidence requirements jsou výjimka z před-agentního preflightu:
`work/evidence_requirements.json` musí připravit autorizovaný evidence agent nebo
člověk jako strukturovaný přehled požadované a dostupné evidence. Potom spusťte
`scripts/check-evidence-presence`; skript artefakt jen ověřuje a zapíše
strukturální `work/media_presence_inventory.jsonl` podle cest, přípon a
deterministických nesémantických metadat nalezených souborů.
Assignment coverage je výjimka z před-agentního preflightu: `work/assignment_coverage_agent.json`
musí připravit autorizovaný text/assignment agent nebo člověk jako strukturovanou
mapu bodů zadání proti dostupné evidenci. Potom spusťte
`scripts/check-assignment-coverage`; skript artefakt jen ověřuje, nevyvozuje
splnění zadání z volného textu a nerozhoduje známku.
Kvantitativní/result claimy jsou stejný typ semantického handoffu:
`work/quantitative_claims.json` připraví autorizovaný
`thesis-quantitative-claims-review` agent nebo člověk, potom spusťte
`scripts/check-evaluation-claims`. Deterministické skripty nerozšiřujte o
raw-text heuristiky pro význam metrik; prose-only metrické claimy má do tohoto
skillu směrovat textový, code nebo figure/media agent.

Theses.cz report podobnosti se importuje jen explicitně přes
`scripts/import-theses-report <case-id> [round-id] REPORT.pdf`. Strukturální
import a `scripts/check-theses-similarity-report` nevydávají verdikt o
plagiátu, autorství ani bodech; podezřelé nebo nevysvětlené shody posuzuje
autorizovaný `thesis-theses-similarity-review` agent v kontextu zadání,
aktuální práce a předchozích roundů. Čistý, očekávaný self-overlap nebo
vysvětlený report má zůstat v oponentské syntéze tichý.

Tyto artefakty jsou poradní. Chybějící evidence je riziko nebo požadavek na
ruční ověření, ne automatický důkaz, že je tvrzení práce nepravdivé.

## Role Packets

Normální optimalizovaná cesta jde přes `review-round-start --profile
opponent_materials` a `prepare-review-round --profile opponent_materials`.
`prepare-review-round` deleguje packet emission a zároveň zapíše
`work/review_role_plan.json`, který je závazný pro vlny agentů a closeout.

Přímý packet helper používejte jen jako nižší recovery/developer povrch, nebo
když to výslovně požaduje konkrétní plán:

```bash
scripts/prepare-opponent-packets <case-id> [round-id]
```

Příkaz vytvoří `work/opponent_packets/*.md` pro role jako assignment/text, code
consistency, code quality, figure/media, literature, typography, Theses.cz
similarity a synthesis.
Packet obsahuje autoritativní vstupy, dostupné work/output artefakty, očekávané
role-owned výstupy a známá omezení. Nenahrazuje skill ani evidence pravidla,
jen zmenšuje prompt drift mezi agenty. Packet generation snižuje opakované
čtení kontextu, ale nesnižuje povinné role, nezávislé review ani manifest
coverage.

Pokud se po vygenerování packetů změní zadání, evidence requirements,
reprodukovatelnost nebo výstupy interních review, packety přegenerujte.
Po každé hlavní vlně použijte odpovídající `scripts/check-review-wave` profil.
Když agent tvrdí, že artefakt zapsal, ale gate ho nenajde nebo odmítne,
rozhoduje file systém a checker.

## Evidence Outputs

Oponentská syntéza má podle dostupných vstupů používat samostatnou interní
evidenci:

- `outputs/revision_diff.md`
- `outputs/code_consistency.md`
- `outputs/code_quality_review.md`
- `outputs/github_code_intake.md`
- `work/quantitative_claims.json`
- `outputs/literature_citation_review.md`
- `outputs/figure_media_review.md`
- `outputs/typography_formal_review.md`
- `outputs/theses_similarity_review.md`
- `work/theses_similarity/assessment.json`
- `outputs/reference_report_comparison.md`
- `outputs/opponent_reading_packet.md`

Pro jádrové code/revision artefakty existují strukturální validátory:

```bash
scripts/check-revision-diff <case-id> [round-id]
scripts/check-code-consistency <case-id> [round-id]
scripts/check-code-quality-review <case-id> [round-id]
scripts/check-literature-citation-review <case-id> [round-id]
scripts/check-evaluation-claims <case-id> [round-id]
scripts/check-theses-similarity-report <case-id> [round-id]
```

Validátory hlídají tvar, konkrétní evidence odkazy, omezení, review status,
placeholdery a úniky interních absolutních cest. Nejsou to judgment enginy.

## Report Quality Controls

Oponentské podklady mají před psaním posudku uchovat jen reportově relevantní
syntézu. Detailní evidence zůstává v role-owned výstupech. Validované
report-quality kontroly v `work/opponent_report_trace.json` nesmí nahradit
role-owned evidence; nesou jen kompaktní odkazy, wording mode, materiality
rozhodnutí, kontroly a typovaná omezení, ne kopie role evidence.

Při syntéze a review posudku kontrolujte zejména:

- splnění zadání po bodech, pokud je zadání dostupné;
- rozdíl mezi "není doloženo v dostupných materiálech" a "nebylo provedeno";
- co testy, experimenty a uživatelské studie skutečně podporují, včetně
  chybějících úloh, instrukcí, pořadí, metrik, datové granularity a nejistoty;
- silná slova jako efektivita, přesnost, použitelnost, intuitivnost, inovace,
  škálovatelnost, robustnost a praktická nasaditelnost proti metrice,
  komparátoru, boundary/stress testu, run/demo důkazu nebo explicitnímu
  změkčení;
- zdroj implementačních tvrzení: text práce, statická kontrola kódu, build/run
  evidence, demo, média, README/config, nebo limitace;
- rozdíl mezi vlastním přínosem studenta a knihovnami, frameworky, platformami,
  assety, šablonami, generated code, AI assistance nebo tutorialy;
- literaturu nejen jako tematickou bibliografii, ale i podle nejbližších
  srovnatelných prací/nástrojů a podpory konkrétních citovaných tvrzení;
- technickou náročnost podle integrace, algoritmické originality,
  implementační hloubky, platformního rizika, evaluační náročnosti a domény;
- úroveň výsledku jako demonstrátor, prototyp, pilotní nástroj,
  prakticky nasaditelný nástroj nebo jiný dobře doložený stav;
- silné stránky proti limitům tak, aby text odpovídal bodům a známce;
- veřejné znění posudku jako závěr nad evidencí, ne jako popis toho, kdy byla
  evidence doplněna, jaký interní checker byl spuštěn nebo jak reviewer k závěru
  procesně došel;
- praktickou použitelnost přiměřeně zadání, fázi práce a tvrzením v práci; u
  demonstrátorů a prototypů nepoužívat produkční připravenost jako výchozí
  hranici neúspěchu;
- otázky k obhajobě jako jednotlivé, zodpověditelné a diagnostické otázky,
  obvykle koncepční nebo interpretační. Procedurální otázky na přesné příkazy,
  konfigurace nebo důvody opomenutí patří do posudku jen tehdy, když řeší
  materiální nejasnost, kterou nejde férově vyjasnit obecnější otázkou.

Čistý návrh posudku má zůstat kompaktní. Tabulky ledgerů, dlouhé checklisty,
raw code diagnostics, citation inventories, experiment-protocol inventories,
interní cesty, hashe a packet detaily patří do interních podkladů nebo
privátního pre-submission checklistu, ne do veřejných polí IS.

## Provenance

Po dokončení dílčího výstupu ho lze zapsat průběžně:

```bash
scripts/register-review-artifact <case-id> <round-id> outputs/code_quality_review.md --agent <producer agent>
```

Helper zapisuje do `work/review_manifest.json` hash artefaktu a pro výstupní
review artefakty i generator/reviewer role, review basis, použitou evidenci,
checky, omezení a informaci, zda syntéza používá konkrétní findings. Pro
operator-only work artefakty zapisuje užší podpůrný záznam s hashem a metadaty.
Tím odpadá ruční rekonstrukce manifestu až po skončení všech agentů.

Po vzniku nebo změně revidovaných podkladů obnovte manifest:

```bash
scripts/init-review-manifest --run-checks <case-id> [round-id]
scripts/check-agent-coverage <case-id> [round-id]
scripts/check-review-manifest --require-complete <case-id> [round-id]
```

Nezávislé finální review se do closeoutu nepřenáší jen závěrečnou zprávou
agenta. Review agent nebo člověk zapíše strukturovaný approval record pod
`work/reviews/*_review.json`, typicky
`work/reviews/opponent_materials_review.json` pro
`outputs/oponent_podklady_revidovane.md` a
`work/reviews/opponent_report_review.json` pro review posudku. Záznam musí
obsahovat verdict, počet blokujících nálezů, reviewer roli, hash revidovaného
artefaktu, hash review basis, pozorované kontroly a omezení. `init-review-manifest`
ho automaticky sesbírá jako supporting work artefakt a propíše aktuální review
metadata do manifestu; pozdější úprava revidovaného artefaktu nebo review basis
pak spadne jako stale hash.
Pro `opponent_report_review` musí observed checks obsahovat
`check-opponent-report:canonical`, `check-opponent-report:clean` a
`check-review-wave.opponent-report.draft`. Pokud je review basis navázaná na
`work/report_calibration_basis.json`, musí záznam obsahovat také
`check-report-calibration`; manifest a wave gate tento helper přidávají jen pro
kalibrovaný draft/review report, ne pro reviewed-materials-only closeout.
Generické `check-opponent-report` není platné manifest/check-ref ani approval
ID; zapište vždy mode-specific `check-opponent-report:canonical` nebo
`check-opponent-report:clean`, aby bylo jasné, jaký artefakt helper ověřil.
Finální
`check-review-wave --workflow opponent_report_review --wave final` běží až nad
hotovým approval recordem, takže se do approval recordu nezapisuje jako jeho
vstupní podmínka.

Approval record se neuzavírá ruční opravou hashe. Po materiální úpravě znovu
spusťte review nebo zapište explicitní typovanou výjimku a omezení.
Když se změní jen operator notes nebo approval record a common briefing hlásí
stale hash, spusťte `scripts/refresh-round-hashes <case-id> [round-id]`.
Tento helper obnovuje jen deterministické hash-bound pomocné artefakty
`work/current_evidence_snapshot.json` a `work/common_briefing.json`; nesmí
nahrazovat review deltu ani novou nezávislou kontrolu. Pokud materiality index
hlásí stale support metadata, nejdřív spusťte `refresh-round-hashes`; když
snapshot stále nejde bezpečně obnovit, opravte jeho explicitní refs přes
`update-current-evidence-snapshot <case-id> [round-id]` a potom znovu spusťte
materiality/closeout kontrolu.

Pokud existuje `outputs/code_consistency.md`, `outputs/code_quality_review.md`,
`outputs/revision_diff.md` nebo manifestem registrované
`work/quantitative_claims.json`, manifest closeout vyžaduje příslušný
strukturální validátor jako passed helper check.
Kalibrační výstupy `outputs/reference_report_comparison.md` a
`outputs/opponent_reading_packet.md` jsou internal-only, ale closeout pro ně
vyžaduje vlastní nezávislý review záznam a aktuální reviewed hash; nesmí být jen
implicitně pokryté pozdější syntézou.

## Reviewer Profile Application States

Reviewer profile can be present in several different senses, and only the later
ones prove application in the opponent report:

- `case.md` names a reviewer profile and `scripts/check-reviewer-profile`
  proves that the profile file exists and is safe to use;
- `work/common_briefing.json` lists the profile as context for role agents;
- `work/report_calibration_basis.json` records the actual profile/operator
  preferences selected for the current opponent report, including hashes,
  `calibration_scope: opponent_report`, applied preference IDs, and structured
  expected report controls;
- `check-report-calibration`, `check-opponent-report --mode canonical`,
  `export-opponent-report`, clean report checks, and independent report review
  prove that the trace/draft/export/review path consumed the current structured
  basis.

Do not treat profile availability alone as evidence that preferences were
applied. Deterministic helpers validate only structured values, hashes, paths,
enums, and stale-input checks; semantic preference selection stays with the
authorized human or agent review step.

The public `profiles/default.md` is allowed to express only generic
opponent-report style preferences such as cautious unchecked-evidence wording,
assignment traceability, rubric-specific comments, balanced strengths and
limitations, point/grade consistency, platform difficulty as one calibration
factor, compact IS prose, and focused defense questions. Personal reviewer
strictness, recurring private phrasing, or one-case calibration belongs in an
ignored local profile, `work/report_calibration_basis.json`, operator notes, or
review deltas for the active round.

When late operator calibration feedback arrives after a draft exists, update or
write `work/report_calibration_basis.json` first. Then refresh
`work/opponent_report_trace.json` if the structured IS values, grade/points,
defense questions, private comment, or report controls changed; regenerate the
canonical draft with `draft-opponent-report --force`; rerun canonical checks;
export a clean report; refresh the manifest; and rerun independent opponent
report review. If the feedback is not applicable, record a typed limitation
with current profile/operator source hashes in `work/opponent_report_trace.json`
and run `scripts/check-report-calibration`; that command succeeds only for a
validated basis or a validated typed not-applicable limitation, not for an
ambiguous profile-context-only state.

Po přečtení podkladů a draftu může oponent zapsat připomínky do
`notes/opponent-report-operator-feedback.md`. Autorizovaný agent nebo člověk je
potom převede do `work/opponent_report_revision_request.json`: typovaného
požadavku na revizi, který hashem váže původní připomínky, revidované podklady,
snapshot původního trace, snapshot původního draftu posudku, kalibrační
use/advisory artefakt, srovnání s profilem a reading packet. Snapshoty patří do
`work/opponent_report_revision_sources/`, aby pozdější přepsání aktivního trace
nebo draftu nezneplatnilo záznam toho, co oponent skutečně četl.
Deterministické kontroly pracují jen s touto strukturou, ne s významem volného
textu v poznámkách.

Když se připomínky použijí, agent nebo člověk upraví
`work/opponent_report_trace.json` a zapíše do něj `calibration_context`.
Ten hashem váže přesné vstupní kalibrační a revizní artefakty, které vedly k
úpravě trace. Potom se draft znovu vygeneruje přes
`scripts/draft-opponent-report --force <case-id> [round-id]`, ověří přes
`scripts/check-opponent-report --mode canonical <case-id> [round-id]` a
vyexportuje přes `scripts/export-opponent-report <case-id> [round-id]`.
Před považováním clean návrhu za sendable obnovte manifest, spusťte
coverage/manifest kontroly a nezávislé review oponentského posudku.

Po lidském dofinalizování a nezávislém review posudku může oponent případ
označit jako kandidáta pro budoucí rozšíření soukromé kalibrace pomocí
`work/opponent_calibration_refresh_eligibility.json`. Tento marker hashem váže
revidované podklady, přijatý trace, finalizovaný draft, review posudku,
snapshot finalizačního manifestu pod
`work/opponent_calibration_refresh_sources/review_manifest.json` a souhlas
oponenta. Snapshot se pořizuje před tím, než se samotný eligibility marker
začne sbírat do aktivního manifestu. Nesmí kopírovat data ani měnit kalibrační
profil; pozdější refresh profilu zůstává samostatný autorizovaný workflow krok.

## Report Draft Boundary

`outputs/oponent_podklady_revidovane.md` jsou interní revidované podklady pro
oponenta. Než z nich vznikne draft posudku, autorizovaný agent nebo člověk musí
připravit `work/opponent_report_trace.json`: strukturované mapování položek FIT
IS, otázek k obhajobě, ručních kontrol a nejistot na aktuální revidované
podklady. `scripts/draft-opponent-report` pak z tohoto trace vytvoří
trace-bound `work/oponent_posudek_draft.md`, ale tento draft není finální
posudek. Jeho privátní checklist nese trace-derived kontroly checked scope,
claim/source ledgeru, claim wording, Theses Checker nebo technického rozsahu a
materiality-bound témat; čistý IS návrh je nesmí kopírovat.

`scripts/check-opponent-report --mode canonical` projde až po lidské kalibraci
bodů, známky a formulací. Ověřuje strukturální tvar draftu, hash trace, hash
revidovaných podkladů a bezpečnost veřejného textu; neporovnává volný text
materiálů a posudku tokenově. `scripts/export-opponent-report` potom vytvoří
`outputs/oponent_posudek_navrh.md`, odstraní pouze source metadata, úvodní
statusové řádky a privátní checklist a spustí i clean kontrolu. Report-review
agenti mají číst clean návrh jako primární text a před otevíráním plných
evidence artefaktů začínat od trace report-quality kontrol a dostupných
`## Synthesis Handoff` sekcí. Clean kontrola hlídá jen strukturu, délkovou
třídu, počet otázek, interní sekce, auditní tabulky a úniky metadat; nehodnotí
semantickou kvalitu posudku.

Finální oponentský gate:

```bash
scripts/review-round-start --profile opponent_report_review <case-id> [round-id]
scripts/prepare-review-round --profile opponent_report_review <case-id> [round-id]
scripts/check-review-wave --workflow opponent_report --wave draft <case-id> [round-id]
scripts/check-review-wave --workflow opponent_report_review --wave final <case-id> [round-id]
scripts/review-round-closeout --profile opponent_report_review <case-id> [round-id]

scripts/review-round-closeout --profile opponent_materials <case-id> [round-id]
scripts/opponent-closeout <case-id> [round-id]
```

`review-round-closeout` je shared closeout: ověří role plan, manifest, coverage,
approval records, unresolved `work/review_deltas/*.json` a profile gate. Před
změnou manifestu kontroluje, že `work/review_run_trace.json` a
`work/review_role_plan.json` patří ke stejnému profilu; při přechodu z
`opponent_materials` na `opponent_report_review` je proto potřeba spustit
profilový start a prepare krok znovu. Pro oponentské materiály potom deleguje
profilové kontroly do `opponent-closeout`,
který znovu projde revidované podklady, report trace, případný report draft,
manifest, agent coverage, private-data kontrolu a skriptovou hygienu. Pending
body, známka a IS volby v bridge draftu jsou v materials closeoutu hlášené jako
samostatný kalibrační stav; striktní draft gate před exportem zůstává
`scripts/check-opponent-report --mode canonical`.

Po skutečném vložení posudku do IS uložte veřejný PDF export přes
`scripts/record-submitted-opponent-report --pdf <pdf> --public-text-file
<public-transcript.md> --recorded-by <name> <case-id> [round-id]`. Záznam se
váže na `outputs/oponent_posudek_navrh.md`,
`outputs/feedback_k_posudku.md` a `work/reviews/opponent_report_review.json`.
Veřejná transkripce má zachovat clean-report Markdown sekce; bez ní helper jen
zkusí raw `pdftotext -layout` a nebere změnu IS PDF layoutu jako ověřený
archive-ready stav.
Pokud se veřejný PDF text liší od clean návrhu jen nemateriálně, každou
změněnou veřejnou sekci klasifikujte přes `scripts/record-submitted-report-delta`;
materiální změny nebo změny selectboxů, bodů, známky a otázek vracejí posudek
do review místo archivace jako přijatý rozdíl.

## Opponent-Facing Boundary

Oponentské podklady a posudek nesmí do prose pro oponenta nebo IS propouštět
interní packet paths, manifest hashe, private URLs, raw PR metadata,
review-thread detaily, raw Theses.cz report URLs/source internals, lokální
workspace cesty ani stav generated draftu. Používejte je pouze jako interní
evidenci a do report-facing textu převádějte jen věcné závěry, jistotu,
omezení a ruční kontroly. Podobnostní report zmiňujte jen tehdy, když
`outputs/theses_similarity_review.md` nese materiální nevyřešený nebo
institucionálně potřebný závěr; čisté a vysvětlené reporty zůstávají tiché.
Stejná hranice platí pro automatické checkery, dodatečně dodané podklady a
review/closeout stav: veřejný text má říci, co z evidence plyne pro hodnocení,
ne jak se evidence v pipeline objevila.
