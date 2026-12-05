# LifeAid AI — SLM ya Huduma ya Kwanza na Usalama wa Nyumbani

Mradi huu unafundisha model ndogo ya lugha (SLM) kwa kutumia `llm-forge` na
`HuggingFaceTB/SmolLM2-135M` (135M parameters), kisha hutoa kiolesura cha kisasa
cha wavuti kwa kutumia Flask. Mafunzo na majibu yote hufanyika kwenye kompyuta
yako; hakuna API ya nje (ChatGPT, Claude, DeepSeek, n.k.) inayotumika.

**Onyo:** Model hii ni kwa mafunzo tu, si mbadala wa daktari. Katika dharura piga
simu ya dharura.

## Vipengele vipya

- **Data pana:** jozi 220 za Kiswahili sanifu katika makundi 8:
  kuzimia/mshtuko (30), kuungua (30), kuvuja damu (40), sumu (30),
  mifupa/viungo (30), usalama wa nyumbani (20), watoto/wazee (20),
  dharura za mazingira (20).
- **Kukataa maswali yasiyo ya mada** (`app/scope_guard.py`): maneno muhimu
  ya Kiswahili na Kiingereza; ujumbe wa kukataa hutolewa kwa lugha ya swali.
- **Kurekebisha makosa ya spelling** (`app/fuzzy_matcher.py`): `rapidfuzz`
  hutafuta swali lililo karibu kwenye data; ukiamua kuthibitisha kabla ya kujibu.
- **Utambuzi wa lugha** (`langdetect`): Kiswahili (`sw`) au Kiingereza (`en`);
  lugha nyingine hupokea jibu la Kiingereza. Kitufe cha SW/EN kwenye ukurasa
  hutoa kipaumbele kwa lugha iliyochaguliwa.
- **Jibu la lugha inayolingana:** model hupewa maagizo ya lugha; kama jibu
  litokea kwa lugha nyingine, jaribio la pili hufanyika.
- **UI ya LifeAid AI:** dark mode, bubbles za mazungumzo, vitufe vya haraka
  (First Aid, Burns, Poisoning, Emergency), hali ya kupakia, na footer
  "Developed by Samweli".
- **Sauti (Web Speech API):** kipaza sauti kinachosikiliza (`sw-TZ` au `en-US`)
  na kusoma jibu; kuna kitufe cha kuzima sauti (Mute). Hakuna API ya nje
  wala malipo; inategemea uwezo wa kivinjari.

## Muundo wa mradi

```
first-aid-model/
├── app/
│   ├── app.py
│   ├── fuzzy_matcher.py
│   ├── scope_guard.py
│   └── templates/
│       └── index.html
├── configs/train.yaml
├── data/first_aid.jsonl
├── models/                      # matokeo ya mafunzo
├── requirements.txt
└── README.md
```

## Kuendesha kwenye kompyuta ya ndani (Local)

### 1. Unda na uwashe mazingira pepe

Windows (PowerShell):

```powershell
cd C:\first-aid-model
python -m venv .venv
Set-ExecutionPolicy -Scope Process -RemoteSigned
.venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
cd first-aid-model
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Sakinisha mahitaji yote

```bash
pip install -r requirements.txt
```

`requirements.txt` ina: `llm-forge-new`, `flask`, `torch`, `transformers`,
`datasets`, `accelerate`, `langdetect`, `rapidfuzz`.

### 3. Fanya mafunzo upya (LoRA, epochs 3)

Kutoka kwenye folda kuu ya mradi:

```bash
llm-forge train --config configs/train.yaml
```

Config muhimu: `HuggingFaceTB/SmolLM2-135M`, `data/first_aid.jsonl`, LoRA
(`r: 16`), `num_epochs: 3`, `output_dir: models/first-aid-lora`.
`serving.merge_adapter: true` pia huhifadhi model iliyounganishwa kwenye
`models/first-aid-lora/merged/`.

### 4. Anzisha Flask app

```bash
python app/app.py
```

Fungua `http://127.0.0.1:5000`.

`app.py` huchagua kiotomatiki: `merged`, model kamili, adapter ya PEFT, au
model ya msingi kama mafunzo bado hayajafanywa (hupakuliwa mara ya kwanza).

## Majaribio ya vipengele vipya

Kwenye kivinjari, au kwa `curl`:

```bash
curl -X POST http://127.0.0.1:5000/ask -H "Content-Type: application/json" -d "{\"question\":\"Nifanye nini mtu anapozimia?\"}"
```

Mifano ya kujaribu:

| Kipengele | Swali la jaribio | Matokeo yanayotarajiwa |
| --- | --- | --- |
| Spelling/uthibitisho | `Nifanye nini mtu anapozimie?` | `need_confirm: true` na swali lililopendekezwa |
| Uthibitisho — Ndiyo | Bonyeza kitufe "Ndiyo..." | Jibu linatolewa kwa swali sahihi |
| Uthibitisho — Hapana | Bonyeza "Hapana, niulize tena" | Sanduku lina safishwa |
| Kukataa nje ya mada | `Niandikaje programu ya Python?` | Ujumbe wa kukataa kwa Kiswahili |
| Kukataa Kiingereza | `How do I bake a cake?` | `Sorry, this system only handles...` |
| Kubadili lugha | Bonyeza `EN`, kisha `How do I stop bleeding?` | Jibu la Kiingereza |
| Sauti | Bonyeza ikoni ya mikrofoni, sema swali | Maneno yanaingia kwenye sanduku |
| Kusoma jibu | Bonyeza ikoni ya spika karibu na jibu | Jibu linasomwa kwa sauti |
| Mute | Bonyeza ikoni ya sauti juu | Kusoma kusimama |

Jaribio la moja kwa moja bila kuanzisha seva:

```bash
python -m py_compile app/app.py app/scope_guard.py app/fuzzy_matcher.py
```

## Kumbukumbu na utendaji (Local)

- `app.py` hutumia `AutoModelForCausalLM.from_pretrained(..., device_map="auto",
  low_cpu_mem_usage=True)`. `accelerate` hugawanya model kwenye GPU/CPU kulingana
  na kumbukumbu iliyopo; kama GPU haipo, yote huenda CPU.
- Kwa model ya 135M, matumizi ni takriban 550 MB (fp32) wakati wa kufanya kazi;
  `device_map="auto"` huzuia upakiaji wa nakala mbili za weights.
- Kama kumbukumbu ni ndogo: punguza `per_device_train_batch_size` na
  `max_seq_length` kwenye `configs/train.yaml`, au funza kwenye mashine yenye
  RAM zaidi kisha nakili `models/first-aid-lora/` kwenye kompyuta ya mtumiaji.
- Kwa CPU polepole, `MAX_NEW_TOKENS` inaweza kupunguzwa kwenye `app.py` (sasa 180).
- Usifungua tabo nyingi zinazotuma maswali wakati model inajibu; app inazuia
  kitufe wakati wa kusubiri (loading state).

## Kwenye PythonAnywhere

1. Pakia mradi, kisha kwenye Bash console:

```bash
cd ~/first-aid-model
python3.11 -m venv .venv
source .venv/bin/activate
pip install --no-cache-dir -r requirements.txt
```

2. Fanya mafunzo kwenye mashine yenye nafasi ya kutosha, kisha upload
   `models/first-aid-lora/` kwenye PythonAnywhere.
3. Web → Manual configuration → Python 3.11; Virtualenv path:
   `/home/<username>/first-aid-model/.venv`.
4. WSGI file:

```python
import sys

path = "/home/<username>/first-aid-model"
if path not in sys.path:
    sys.path.insert(0, path)

from app.app import app as application
```

5. Bonyeza Reload. Badilisha `<username>` na jina lako.

## Kutatua matatizo

- `ModuleNotFoundError` — hakikisha `.venv` imewashwa na `pip install -r requirements.txt`
  imekamilika.
- `OSError: Repo id must use...` — tumia toleo la sasa la `app.py` linalotumia
  jina la model kama string kwenye Windows.
- `CUDA out of memory` — punguza batch size kwenye `configs/train.yaml`.
- Sauti haifanyi kazi — jaribu Chrome/Edge; Web Speech API haipatikani kwenye
  kivinjari chote, na utambuzi wa Kiswahili unategemea sauti iliyopo kivinjari.
