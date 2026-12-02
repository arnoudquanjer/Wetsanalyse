# Wetsanalyse

JSON-gegevens voor de nieuwe lokale Wetsverkenner. Alleen de expliciet gekozen
peildatumstand per wet wordt opgenomen; zie `selectie.json`.

## Selectie

- Jeugdwet: 1 januari 2027.
- Wet op de lijkbezorging: 1 januari 2026.
- Inburgeringswet, Participatiewet, Wet SUWI, Wet gemeentelijke schuldhulpverlening
  en Wet maatschappelijke ondersteuning 2015: 1 juli 2026.

Oudere versies en de overkoepelende bestuurscontext worden niet overgenomen.
De oorspronkelijke analyses en skills blijven intact in de bronvault.

## Gegevens en vereenvoudiging

`catalogus.json` verwijst naar de vijf logische JSON-ingangen per wet/stand:
manifest, analyse, bronnen, documenten en modellen. Alle gedeelde teksten,
bronverzamelingen, bewijscontext en andere herhaalde waarden worden eenmaal
opgeslagen onder `pool/`. Collecties en poolindexen zijn begrensd opgesplitst.
Bronbijlagen blijven beschikbaar als gedeelde tekst of lossless gzip/base64-JSON.

Iedere bestaande claim behoudt zijn eigen ID, onderwerp, veld, waarde, basis,
bronnen, redenering, onzekerheid en status. Gedeelde tekst is geen gelijkstelling
van juridische uitspraken. De lezer reconstrueert de logische gegevens; de
applicatie hoeft de opslagstructuur niet zelf te implementeren.

Herhaalde export-Invoer, oude revisies, tijdelijke herstelkopieën, bouwcontroles,
native diagramrenders en oude afgeleide veldhashindexen worden niet gekopieerd.
Unieke notitietekst en modelrecords blijven behouden. JSON-opmaak en objectveldvolgorde
worden genormaliseerd; alle inhoudelijke waarden en lijstvolgorden blijven gelijk.
Officiële XLSX-/ZIP-bronbijlagen worden wel behouden; gegenereerde herstel-ZIP's niet.
Zie `json-omvang-onderzoek.json` en `contracts/MIGRATIEPROFIEL.md` voor de onderbouwing.

## Lezen

Python 3.9+ zonder extra pakketten:

```sh
python3 -B scripts/read_analysis.py .
python3 -B scripts/read_analysis.py . --stand jeugdwet-2027-01-01 --collection elements --limit 5
python3 -B scripts/read_analysis.py . --stand jeugdwet-2027-01-01 --collection concepts --limit 5
```

## Controleren en opnieuw opbouwen

```sh
python3 -B scripts/verify_migration.py .
```

`behoudscontrole.json` bevat de werkelijk uitgevoerde vergelijking, inclusief
hercontrole van de oorspronkelijke bestanden. `migratie-diagnostiek.json` bevat
bestaande lacunes, bronafwijkingen en concrete weggelaten paden. Dit is behoud van
bestaand bewijs, geen nieuwe juridische review of actualiteitsverklaring.

Een nieuwe migratie schrijft naar een nieuwe lege uitvoermap:

```sh
python3 -B scripts/migrate_legacy.py --vault /absoluut/pad/naar/vault --output /absoluut/pad/naar/nieuw --selection selectie.json
python3 -B scripts/complete_source_binaries.py /absoluut/pad/naar/nieuw --vault /absoluut/pad/naar/vault
python3 -B scripts/compact_packs.py /absoluut/pad/naar/nieuw
python3 -B scripts/verify_migration.py /absoluut/pad/naar/nieuw --source-vault /absoluut/pad/naar/vault --report /absoluut/pad/naar/nieuw/behoudscontrole.json
```

Gemigreerde gegevens gebruiken het expliciete profiel 3.1 `legacy-preserving-v1`,
met status draft. Nieuwe analyses gebruiken native contract 4.0; bestaande 3.0-bundels blijven leesbaar. Bestaande
premissen, bewijsregels of accordering worden tijdens import niet verzonnen.

## Eigen lokale gegevensservice

Deze repository staat los van Wetsverkenner, in de map `../Wetsanalyse` naast het
applicatieproject. De Docker-image bevat alleen de lezer. Analysegegevens worden
als afzonderlijke alleen-lezen mounts gekoppeld; de Obsidian-vault wordt niet gemount.

```sh
docker compose up -d --build
```

De JSON-service staat op `http://localhost:8083`: `/health`, `/api/analyses` en
`/api/analyses/{stand_id}/{collection}?offset=0&limit=20`. Dit is de afzonderlijke
gegevensinvoer; de aparte Wetsverkenner-applicatie leest deze service.


## Lees-API voor Wetsverkenner

De aparte Wetsverkenner-container leest via `http://wetsanalyse:8080` op het
Docker-netwerk `wetsanalyse_default`. Geen analysebestanden worden naar de
verkennercontainer gekopieerd of daarin gemount.

`GET /api/analyses/{stand_id}/{collection}` accepteert `offset`, `limit` (1–100),
`q` (inhoud zoeken), `kind`, `id` (exact) en `subject` (expliciet relatie-eindpunt
of claimonderwerp). Beschikbaar: elements, concepts, relations, claims, sources,
issues, coverage, lineage, registers, documents, models en manifest. De laatste
levert metadata in plaats van een pagina. `models?id=...` levert ook bestaande
elementen, relaties en views van dat model; beslissingen blijven in de JSON-opslag.

Per verzoek worden de manifesthash, vier payloadhashes en standidentiteiten
gecontroleerd. Native 4.0, het eerdere 3.0 en migratieprofiel 3.1 worden expliciet onderscheiden.
De poollezer en maximaal zes leescollecties worden in geheugen hergebruikt.
Herstart de service na een databundelupdate om deze caches te vernieuwen.
Het eerste inhoudelijke verzoek kan ongeveer een minuut duren; grote
bewijsclaimzoekopdrachten kunnen langer duren. Dit verandert geen broninhoud.

API-controles: `python3 -B -m unittest discover -s tests -v`.


De lees-API ondersteunt ook `kinds` (kommalijst van oorspronkelijke canonieke
soorten) en `basis` (de geregistreerde elementbronbasis). `summary` levert de
aantallen per canonieke soort en basis binnen die selectie. Dit ondersteunt de
vraaggerichte leesroutes van Wetsverkenner zonder modeltypen tot canonieke
soorten om te zetten of nieuwe juridische relaties af te leiden.


## Centrale context-, actor- en instrumentselectie

`GET /api/analyses/{stand_id}/filter-options` ontsluit uitsluitend eigen bewaarde
registraties: scope-instrumenten, actoren/rollen, het exacte Organisatiecontext.json
met beoordeling en navigatiegrenzen, bronlabels en de eigen standaardselectie.
Standaardkeuzes uit de oude verkenner staan compact in scripts/filter_defaults.json,
met zeven exacte analyse-ID/stand-ID-sleutels. Er zijn geen historische standaliases.

Alleen-lezen collectieverzoeken accepteren een `selection`-JSON-parameter met
schema_version 1.0, stand_id, revision, context_reach (direct/context) en de drie
dimensies instruments/actors/contexts. Iedere dimensie heeft mode (all/selected)
en ids. De server valideert versie, stand en revisie voordat de filtergraaf wordt
opgebouwd. Binnen een dimensie geldt OF; tussen dimensies EN. Een lege selected-lijst
is Geen. Onbekende IDs blijven behouden in unavailable_choices, zonder vervanging.

organization_context.py en organization_limits.py zijn byte-identiek overgenomen
uit de bestaande leeslaag. De adapter central_selection.py leest dezelfde bestaande
canonieke en ArchiMate-identiteiten, claims en bronrefs. Historische relaties en
beoordeelde stopregels blijven gerespecteerd. De twee-staps actorrolnavigatie en de
bestaande eenstapsnormgrondslag voor instrumenten zijn overgenomen; er ontstaat
geen nieuwe juridische relatie of verantwoordelijkheid. Geen selectie op namen
zonder een expliciete bronreferentie.

De hashgecontroleerde claimveldprojectie leest IDs, onderwerpen, bronrefs en status
zonder grote claimwaarden uit te vouwen. Twee filtergrafen worden begrensd in
geheugen hergebruikt. Een eerste grote stand kan ongeveer een minuut duren.
De oorspronkelijke analyse-/bron-/pool-/archiefbestanden wijzigen niet.

Elementen en samenvatting delen hun selectie; relaties vereisen twee zichtbare
eindpunten, claims volgen hun geselecteerde onderwerp. Bronpassages volgen de
instrumentselectie. Begrippen gebruiken eigen bronrefs en bestaande,
hashgebonden concept-elementkoppelingen. Modellen, originele documenten en
analysebrede aandachtspunten/dekking blijven volledig; oorspronkelijke details
blijven op ID leesbaar met hun volledige bewijs.


## Gegevensstromen en uitwisselstandaarden

De leesroutes **Gegevensstromen** en **Uitwisselstandaarden** lezen via Wetsanalyse
de bestaande rapporten uit het JSON-archief van de gekozen stand. Er worden geen
nieuwe juridische conclusies of standaardtoepasselijkheden afgeleid. Kaarten,
leesdiagrammen, rapportonderdelen en detailvensters behouden voorwaarden,
onzekerheden, veldbewijs, modelmatches en bronverwijzingen. Een leesdiagram toont
afzonderlijke geregistreerde uitwisselingen, geen procesvolgorde.

De expliciete profielen markdown-v1, native-json-v1, scope-json-v1 en register-json-v1
gebruiken de overgenomen oorspronkelijke lezers. De Wetsanalyse-service bewaart
eventuele aanvullende publicatiekeuzes in `scripts/flow_publications.json`; deze
bevatten exacte stand-/analyse-identiteiten. Er is geen detectie op bestandsnaam of
automatische keuze van een andere analyse. Analysebundels blijven ongewijzigd.

Centrale bron-, actor- en contextfilters gebruiken eigen bewijs en bestaande
expliciete modelkoppelingen. Technische bronregistraties en het volledige originele
rapport zijn afzonderlijk en ongefilterd leesbaar. Een technisch document is geen
juridisch verplichtingsbewijs. Ontbrekende standaardregistraties betekenen niet
dat er geen standaard bestaat.

Alle zeven geselecteerde standen hebben een geaccepteerd rapport. Wmo bevat vijf
standaardregistraties; SUWI bevat 243 stromen en acht standaarden. Het SUWI-rapport
bewaart een oudere volledige analysehash. Een afzonderlijk, hashgebonden bewijs in
de Wetsanalyse-map `publications/suwi-2026-07-01` valideert de koppeling aan de
huidige geselecteerde stand: scope, alle 1.601 bronrecords en alle 375 gebruikte
normen, processen en modeldoelen zijn exact gelijk aan een bewaarde export.
De oorspronkelijke cd1a-analysebytes zijn niet teruggevonden; volledige gelijkheid
met die eerdere versie wordt niet geclaimd. Latere wijzigingen in capabilities en
dataobjecten veranderen de volledige analysehash. De herbinding wijzigt geen analyse,
rapportveld, modelmatch, juridische status of bronbewijs. De interface toont de
herkomst en grenzen. Iedere gewijzigde afhankelijkheid of identiteit blokkeert de
koppeling opnieuw. Het oude blokkaderapport in `checks` blijft historisch bewijs.

Migratieprofiel 3.1 bewaart JSON-waarden en de geregistreerde oorspronkelijke
SHA/omvang, maar niet de oorspronkelijke witruimte of sleutelvolgorde. De
archiefadapter controleert gepoolde inhoud en gebruikt expliciet de geregistreerde
oorspronkelijke identiteit. Hij claimt geen herberekening van ontbrekende
oorspronkelijke JSON-opmaakbytes. Tekst en binaire bronbytes worden wel exact
gereconstrueerd en gecontroleerd. Zie `contracts/flow-reader-origin.json` en
`checks/original-flow-reader-gates.json`. Presentatievelden met geserialiseerde
JSON kunnen een andere sleutelvolgorde tonen; alle inhoudelijke waarden blijven
gelijk. De leeslaag maakt geen actieve bron-SVG beschikbaar.


Het SUWI-herbindingsbewijs en de verliesloze vergelijkingsprojectie staan buiten
`analyses/` in `publications/`, via een aparte alleen-lezen Docker-mount. De
projectie bevat uitsluitend de 375 gebruikte records, scope en het bronregister
uit de bewaarde export. De JSON-envelop gebruikt `gzip-base64-json-v1`; de lezer
controleert envelophash, uitgepakte inhoudshash en alle afhankelijkheidshashes.
De volledige exportanalyse wordt niet nogmaals opgeslagen. Reproduceer de
alleen-lezen vergelijking met `scripts/inspect_flow_binding.py REPORT COMPARISON SELECTED`.
Zie `checks/suwi-binding-investigation.json` en `checks/suwi-record-preservation.json`.


## Alleen-lezen detailbundels

`GET /api/analyses/{stand}/details?id={exact-id}&kind={elements|relations|sources}` levert de bestaande registratie,
volledige eigen claims en modelbeslissingen, bronrecords, directe relaties,
leesnamen van gekoppelde elementen en expliciete modelregistraties. Er is geen
matching op naam, verwisseling van stand of nieuwe inhoudelijke relatie.
De bronregisters en gegevensservice blijven los van de gebruikersinterface.
Detailbundels zijn ongefilterd, met behoud van het bewijs buiten een centrale
selectie. Collectie- en poolhashes worden gecontroleerd; claimwaarden van andere
subjecten worden niet uitgevouwen. Er worden geen analysebestanden geschreven.


Oorspronkelijke modelweergaven worden apart als hashgebonden JSON gepubliceerd in
`publications/model-scenes-v1`. De API biedt `model-views` (catalogus of één view)
en `model-records` (exact modelonderdeel). Posities, routes en teksten komen uit
de oorspronkelijke weergaven; ArchiMate-typesymbolen volgen geregistreerde typen.
BPMN blijft BPMN. De oorspronkelijke analysebundels blijven intact.
De scènes bevatten uitsluitend veilige tekenprimitieven en lokale markers.
Herbouw: `scripts/compile_model_scenes.py --vault PAD --data-root PAD --output PAD`
met optioneel `--export-bindings PAD` voor bestaande gevalideerde exportbindingen.
De vault is alleen nodig bij herbouw en wordt niet in Docker gemount.

SUWI: 243 bestaande ArchiMate-exportviews zijn expliciet gepubliceerd voor
`suwi-2026-07-01`. Het oorspronkelijke model.json en de oude app registreerden
geen views; de naastliggende zelfstandige export is aan exact dezelfde analysehash
gebonden. Het bewijs staat in `publications/model-scenes-v1/suwi-import-check.json`.
Alle 813 nodeposities en 538 verbindingen blijven behouden. Oudere registers met
afwijkende analysehash zijn niet stilzwijgend opnieuw gekoppeld. Exportbindings
worden blijvend bewaard in `export-bindings.json` naast de viewindexen.

Laadvoortgang: `GET /api/analyses/{stand_id}/load-progress` levert stand, revisie,
percentage en laadfase. De route start geen taak en wacht niet op de graaflock.
De voortgang volgt gecontroleerde indexdelen (0–50%) en afgeronde laadfasen
(50–100%); deze weging is geen schatting van verstreken of resterende tijd.


## Nieuwe analyses en revisies (4.0)

[CONTRACT4.md](contracts/CONTRACT4.md) beschrijft de vaste beheerroute en alle opdrachten.
De zelfstandige JSON-skills staan in de naastliggende Wetsverkenner-repository.
Oude analyses worden niet automatisch gemigreerd. Nieuwe bundels gebruiken zelfstandige
ArchiMate/BPMN-modelidentiteiten, eigen modelbeslissingen en expliciete canonieke mappings.

```sh
python3 -B scripts/extract_sources.py --metadata /pad/intake.json --output /nieuw/conceptpad
# Na inhoudelijke analyse en review: nieuw manifest sealen en bundel valideren.
python3 -B scripts/register_bundle.py register . /pad/naar/afgeronde-bundel
python3 -B scripts/register_bundle.py list .
python3 -B scripts/register_bundle.py verify .
```

Registratie schrijft onveranderbare `analyses/native4-*`-revisies, een atomisch
`registry/catalogus.json` en gedeelde originele bronbytes in `blobs/sources/`.
Gelijke bronbytes worden één keer opgeslagen; bronmetadata en juridische claims
worden niet samengevoegd. Volgende revisie: expliciet `--select-revision`.
`select` wisselt naar een bewaarde revisie; `export` maakt een portable JSON-bundel.
Bewaar register, nieuwe revisies en bronblobs samen in Git. Er is geen automatisch wissen.

De nieuwe register- en blobmappen hebben eigen readonly Docker-directorymounts.
Registratie maakt een revisie zichtbaar zonder nieuwe image; de service controleert
hashes en gebruikt revisiegebonden caches. De legacy-rootcatalogus, pool en analyses
blijven intact. De verkenner-image bevat deze gegevens niet; de vault blijft buiten Docker.
Bronintake bevestigt nooit zelfstandig juridische geldigheid. Technische controle
is geen juridische volledigheids- of actualiteitsverklaring.
