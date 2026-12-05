import re
from pathlib import Path

from flask import Flask, jsonify, render_template, request, session
app = Flask(__name__)
app.secret_key = 'lifeaid_secret_key'
from rapidfuzz import fuzz, process
from langdetect import DetectorFactory, detect

# ============================================================
# SEARCH-FIRST: Load ALL data at startup
# ============================================================
BASE_DIR = Path(__file__).resolve().parent.parent

# Load all JSONL data files at startup
ALL_DATA = []

def load_all_data():
    """Load all JSONL data files into memory at startup."""
    global ALL_DATA
    import json
    
    data_dir = BASE_DIR / "data"
    if not data_dir.exists():
        return
    
    # Load lifeaid_final_dataset.jsonl
    dataset_file = data_dir / "lifeaid_final_dataset.jsonl"
    if dataset_file.exists():
        with open(dataset_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        ALL_DATA.append(entry)
                    except json.JSONDecodeError:
                        continue
    
    # Load greetings_data.txt (already JSONL)
    greetings_file = data_dir / "greetings_data.txt"
    if greetings_file.exists():
        with open(greetings_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        ALL_DATA.append(entry)
                    except json.JSONDecodeError:
                        continue
    
    # Load self_identity data
    identity_file = data_dir / "lifeaid_ai_self_identity.jsonl"
    if identity_file.exists():
        with open(identity_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        ALL_DATA.append(entry)
                    except json.JSONDecodeError:
                        continue
    
    # Load new first aid dataset
    first_aid_file = data_dir / "lifeaid_ai_first_aid_dataset.jsonl"
    if first_aid_file.exists():
        with open(first_aid_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        ALL_DATA.append(entry)
                    except json.JSONDecodeError:
                        continue

    # Load about/lifeaid data
    about_file = data_dir / "about_lifeaid.jsonl"
    if about_file.exists():
        with open(about_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        ALL_DATA.append(entry)
                    except json.JSONDecodeError:
                        continue

# Load data at startup
load_all_data()

MODEL_KIND = "SmolLM2-135M"

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", model_kind=MODEL_KIND)

try:
    from .fuzzy_matcher import find_best_match
    from .scope_guard import EMERGENCY_TERMS, is_in_scope, refusal_message, is_emergency
except ImportError:
    from fuzzy_matcher import find_best_match
    from scope_guard import EMERGENCY_TERMS, is_in_scope, refusal_message, is_emergency

DetectorFactory.seed = 0

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models" / "first-aid-lora"
BASE_MODEL = "HuggingFaceTB/SmolLM2-135M"

PROMPT_TEMPLATE = (
    "Below is an instruction that describes a task. "
    "Write a response that appropriately completes the request.\n\n"
    "### Instruction:\n{question}\n\n### Response:\n"
)

LANGUAGE_DIRECTIVES = {
    "sw": "Jibu swali lifuatalo kwa Kiswahili sanifu.\n\n",
    "en": "Answer the user's question in English faithfully.\n\n",
}

EMERGENCY_OVERRIDE_EN = "This is a medical emergency! Call emergency services immediately (in Tanzania dial 112) or go to the nearest hospital. First aid can stabilize the person until help arrives. Keep the person calm and do not leave them alone."
EMERGENCY_OVERRIDE_SW = "Ni dharura ya kimatibabu! Piga simu ya huduma ya dharura mara moja (Tanzania: 112) au nenda hospitali iliyo karibu. Huduma ya kwanza inaweza kumtuliza mtu hadi msaada ufike. Mtulize mtu na usimwache peke yake."

DEVELOPER_RESPONSES = {
    "en": "I am LifeAid AI, a first aid assistance chatbot.",
    "sw": "Mimi ni LifeAid AI, programu yenye kuuliza kusaidia kuhifadhi usalama wa afya na kutoa elimu ya huduma ya kwanza.",
}

DEVELOPER_IMAGE_HTML = '<div style="display: flex; align-items: center; gap: 15px; text-align: left; background: #1e1e1e; padding: 15px; border-radius: 10px; margin-top: 10px;"><img src="/static/samweli-developer.jpg" style="width: 100px; height: 100px; object-fit: cover; border-radius: 50%; border: 2px solid #5c9ead;"><div><h4 style="margin: 0; color: #fff;">Samweli Hezekia Mwalugaja</h4><p style="margin: 5px 0; color: #bbb; font-size: 13px;">Developer of LifeAid AI</p><p style="margin: 5px 0; color: #ddd; font-size: 14px;">I built LifeAid AI to help the community with first aid guidance.</p></div></div>'

TRUST_RESPONSES = {
    "en": "I am developed by Samweli Hezekia Mwalugaja to provide first aid guidance and support.",
    "sw": "Ninalizwa na Samweli Hezekia Mwalugaja kujenga programu wa usaidizi wa afya ya kwanza.",
}

HELP_RESPONSES = {
    "en": "Hello! I am LifeAid AI. How can I help you today?",
    "sw": "Habari! Mimi ni LifeAid AI. Naweza kukusaidiaje leo?",
}

GREETING_RESPONSES = {
    "en": "Hello! I am LifeAid AI. How can I help you today?",
    "sw": "Habari! Mimi ni LifeAid AI. Naweza kukusaidiaje leo?",
}

# Quick prompt responses for common topics (with newline formatting after numbers)
QUICK_PROMPT_RESPONSES = {
    "en": {
        "first_aid": "First aid is the immediate help given to someone who is injured or suddenly becomes ill, before professional medical help arrives.\nPurpose: it saves lives, stops the problem from getting worse, and helps the person recover.\nSteps:\n1. Make sure the area is safe for you and the injured person.\n2. Check if the person is conscious and breathing normally.\n3. Call emergency services if the situation is serious.\n4. Give the right help: stop bleeding, cool burns, keep the person warm and calm.\n5. Do not move someone with a suspected serious injury unless there is danger.\nSafety: wear gloves or use a clean cloth, avoid contact with blood, and never give food or drink to an unconscious person.\nGet emergency help if the person is unconscious, not breathing, bleeding heavily, badly burned, or not improving.",
        "burns": "Burns are injuries to the skin caused by heat, hot liquids, chemicals, electricity or friction.\nPurpose: first aid relieves pain and prevents infection and further damage.\nSteps:\n1. Remove the person from the source of the burn.\n2. Cool the burn under cool running water for 20 minutes.\n3. Remove rings, watches or tight clothing near the burn if they are not stuck to the skin.\n4. Cover the burn loosely with a clean, non-stick cloth or cling film.\nSafety: do NOT use ice, toothpaste, oil, butter or other home remedies. Do not burst blisters.\nGet medical help for large or deep burns, burns on the face, hands, feet, joints or genitals, chemical or electrical burns, or for children and the elderly.",
        "poisoning": "Poisoning happens when someone swallows, breathes in, or touches a harmful substance.\nSteps:\n1. Move the person away from the poison if it is safe to do so.\n2. Do NOT make the person vomit.\n3. Do NOT give food, milk, water or any other substance by mouth unless a poison specialist or qualified medical professional tells you to.\n4. Keep the container or a sample of the substance to show the medical team.\nSeek urgent professional help: call emergency services or go to the nearest hospital immediately. If the person is unconscious or not breathing, get emergency help now.",
        "emergency": "For a medical emergency, act fast.\nSteps:\n1. Make sure the area is safe.\n2. Check if the person responds and is breathing.\n3. Call emergency services right away (in Tanzania dial 112) and give your location and the person's condition.\n4. Stay with the person and give first aid if you can: stop heavy bleeding, and start CPR if the person is not breathing and you are trained.\n5. Do not leave the person alone.\nGet the person to the nearest health facility as soon as possible.",
        "fainting": "Fainting is a short loss of consciousness caused by a temporary drop in blood flow to the brain.\nSteps:\n1. Check that the person responds and is breathing normally.\n2. If they are breathing, lay them flat and, if it is safe, raise the legs a little.\n3. Loosen tight clothing and give fresh air.\n4. Check for injuries from the fall.\nSafety: if the person does not wake up quickly, is not breathing, or has warning signs (chest pain, severe bleeding, injury), treat it as an emergency.\nSeek emergency help if they do not recover promptly or have chest pain, difficulty breathing, or were injured.",
    },
    "sw": {
        "first_aid": "Huduma ya kwanza ni msaada wa haraka unaotolewa kwa mtu aliyejeruhiwa au anayeugua ghafla kabla ya kupata matibabu ya kitaalamu.\nLengo: kuokoa maisha, kuzuia hali kuwa mbaya zaidi, na kumsaidia mgonjwa kupona.\nHatua:\n1. Hakikisha eneo ni salama kwako na kwa mtu aliyejeruhiwa.\n2. Angalia kama mtu ana fahamu na anapumua vizuri.\n3. Piga simu ya dharura ikiwa hali ni mbaya.\n4. Toa msaada unaofaa: zuia damu, poza moto kwa maji baridi, mfanye mtu kuwa na joto na utulivu.\n5. Usimsogeze mtu mwenye jeraha kubwa isipokuwa kuna hatari.\nTahadhari: vaa glavu au tumia kitambaa safi, epuka kugusa damu, na usimpe mtu asiye na fahamu chakula wala kinywaji.\nTafuta msaada wa dharura ikiwa mtu hana fahamu, hapumui, anavuja damu nyingi, ameungua sana, au hali haiboreki.",
        "burns": "Kuungua ni jeraha la ngozi linalosababishwa na moto, maji ya moto, kemikali, umeme au msuguano.\nLengo: huduma ya kwanza hupunguza maumivu na kuzuia maambukizi na madhara zaidi.\nHatua:\n1. Mtoe mtu kwenye chanzo cha moto.\n2. Poza eneo lililoungua chini ya maji baridi yanayotiririka kwa dakika 20.\n3. Ondoa pete, saa au nguo zinazobana karibu na eneo ikiwa hazijashikamana na ngozi.\n4. Funika eneo kwa kitambaa safi kisichoshikamana au plastiki safi.\nTahadhari: USITUMIE barafu, dawa ya meno, mafuta, siagi au dawa za kienyeji. Usitumbue malengelenge.\nNenda hospitalini kama eneo ni kubwa au kirefu, kama limeungua uso, mikono, miguu, viungo au sehemu za siri, kama ni moto wa kemikali au umeme, au kwa mtoto na mzee.",
        "poisoning": "Kuchukua sumu hutokea mtu anapomeza, kuvuta au kugusa kitu chenye madhara.\nHatua:\n1. Mtoe mtu mbali na sumu ikiwa ni salama.\n2. USIMFANYE mtu atapike.\n3. USIMPE chakula, maziwa, maji au kitu kingine kinywani ila mtaalamu wa sumu au daktari aliyehitimu akikuelekeza.\n4. Weka kifungashio au sampuli ya kitu hicho kuwapa madaktari.\nTafuta msaada wa haraka: piga simu ya dharura au nenda hospitali iliyo karibu mara moja. Ikiwa mtu hana fahamu au hapumui, tafuta msaada wa dharura sasa.",
        "emergency": "Kwa dharura ya kimatibabu, fanya haraka.\nHatua:\n1. Hakikisha eneo ni salama.\n2. Angalia kama mtu anaitikia na anapumua.\n3. Piga simu ya dharura mara moja (Tanzania: 112) na toa mahali ulipo na hali ya mtu.\n4. Kaa na mtu na toa huduma ya kwanza ikiwa unaweza: zuia damu nyingi, na anza CPR ikiwa mtu hapumui na umefunzwa.\n5. Usimwache mtu peke yake.\nMpeleke mtu kwenye kituo cha afya kilicho karibu haraka iwezekanavyo.",
        "fainting": "Kuzimia ni kupoteza fahamu kwa muda mfupi kutokana na kupungua kwa damu kuelekea ubongo.\nHatua:\n1. Angalia kama mtu anaitikia na anapumua vizuri.\n2. Ikiwa anapumua, mlaze chali na, ikiwa ni salama, ainue miguu kidogo.\n3. Fungua nguo zinazobana na mpe hewa safi.\n4. Angalia majeraha ya kuanguka.\nTahadhari: ikiwa mtu haamki haraka, hapumui, au ana dalili za hatari (maumivu ya kifua, damu nyingi, jeraha), chukulia kama dharura.\nTafuta msaada wa dharura ikiwa hapati fahamu haraka au ana maumivu ya kifua, shida ya kupumua, au amejeruhiwa.",
    },
}

# Quick prompt key mappings (with and without underscores/spaces)
QUICK_PROMPT_KEY_ALIASES = {
    "en": {
        "first_aid": ["first aid", "first_aid", "what is first aid", "what should i do for first aid"],
        "burns": ["burns", "kuziwala", "what should i do if someone gets burned", "someone gets burned", "burn treatment"],
        "poisoning": ["poisoning", "utumshirikiwa", "what should i do if someone is poisoned", "someone is poisoned", "poison ingestion"],
        "emergency": ["emergency", "darura", "what should i do in an emergency", "medical emergency"],
        "fainting": ["fainting", "kuzimia", "what should i do if someone faints", "someone faints", "fainting episode"],
    },
    "sw": {
        "first_aid": ["kusanywa", "first_aid", "huduma ya kwanza ni nini", "unaweza kueleza huduma ya kwanza"],
        "burns": ["kuziwala", "kuziwala", "unatumie mtu akipata burns", "mtu akipata burns", "kuungua"],
        "poisoning": ["utamshirikiwa", "utumshirikiwa", "unatumie mtu akipata poisoning", "mtu akipata poisoning", "sumu"],
        "emergency": ["darura", "darura", "unatumie mtu akipata emergency", "darura la afya", "kwa kimwili"],
        "fainting": ["kuzimia", "kuzimia", "unatumie mtu akipata fainting", "mtu akifaintia", "kuzimia mtu"],
    },
}

# Clarification questions for ambiguous or body-part queries
# When LifeAid AI cannot determine the appropriate guidance,
# it asks a clarification question with radio button options.
CLARIFICATION_QUESTIONS = {
    "en": {
        "head": {
            "question": "Pole for head pain. Please help me choose the right guidance. How is your pain?",
            "options": [
                "Mild pain.",
                "Moderate pain.",
                "Severe pain.",
                "Started recently and is severe.",
                "Not sure.",
            ],
        },
        "stomach": {
            "question": "Which part of your stomach hurts? Please help me give you the right advice.",
            "options": [
                "Upper stomach.",
                "Lower stomach.",
                "Left side.",
                "Right side.",
                "All over stomach.",
                "Not sure.",
            ],
        },
        "faint": {
            "question": "How many times has the person fainted? Please help me give the right response.",
            "options": [
                "Fainted twice.",
                "Fainted three times.",
                "Fainted until now.",
                "Fainted easily.",
                "Not sure.",
            ],
        },
        "poisoning": {
            "question": "Was someone poisoned? Please help me give the right response.",
            "options": [
                "Used water.",
                "Used milk.",
                "Vomited.",
                "Taken medicine.",
                "Not sure.",
            ],
        },
        "burn": {
            "question": "Someone has been burned? Please help me give the right first aid guidance.",
            "options": [
                "Cool with water.",
                "Apply medicine.",
                "Check the area.",
                "Go to hospital.",
                "Not sure.",
            ],
        },
        "general_symptom": {
            "question": "Please describe the symptoms in more detail so I can give you the right first aid guidance.",
            "options": [
                "Describe symptoms.",
                "I'm not sure.",
                "Need medical help.",
            ],
        },
    },
    "sw": {
        "kichwa": {
            "question": "Pole kwa maumivu ya kichwa. Naomba nikuelewe vizuri ili nikupe mwongozo unaofaa. Maumivu yako yakoje?",
            "options": [
                "Maumivu madogo.",
                "Maumivu ya wastani.",
                "Maumivu makali sana.",
                "Yameanza ghafla na ni makali sana.",
                "Sina uhakika.",
            ],
        },
        "tumbo": {
            "question": "Maumivu ya tumbo yako sehemu gani? Naomba nisiseke rigonje unaofaa.",
            "options": [
                "Juu ya tumbo.",
                "Chini ya tumbo.",
                "Upande wa kulia.",
                "Upande wa kushoto.",
                "Tumbo lote.",
                "Sina uhakika.",
            ],
        },
        "kufaicha": {
            "question": "Mtu awezekuzia mara gani? Naomba eleze kuhusu hali yake ili nisubude jibu sahihi.",
            "options": [
                "Amezimia pili.",
                "Amezimia tisa.",
                "Amekuwa unconscious hadi saa hii.",
                "Amekuwa na dhiki rahisi.",
                "Sina uhakika.",
            ],
        },
        "utamshirikiwa": {
            "question": "Mtwa ameatumikana? Naomba eleze kunaotumika jinsi ili nisubude jibu sahihi.",
            "options": [
                "Kutumia maji.",
                "Kutumia maziwa.",
                "Kupumua.",
                "Kuchukua dawa.",
                "Sina uhakika.",
            ],
        },
        "kuungua": {
            "question": "Mtu akipata burns? Naomba eleze kwenye chozi gani nipe mwongozo unaofaa.",
            "options": [
                "Kupumua.",
                "Kuchukua dawa.",
                "Kulimlikia eneo lililoungua.",
                "Nenda hospitalini.",
                "Sina uhakika.",
            ],
        },
        "general_symptom": {
            "question": " Tafadhali eleze zaidi kuhusu tatizo lako ili nitanishe jibu sahihi.",
            "options": [
                "Eleza zaidi.",
                "Sina uhakika.",
                "Hitimaye daktari.",
            ],
        },
    },
}

# Area responses for help topic selection
AREA_RESPONSES = {
    "en": {
        "burns": "Burns: Cool under running water for 10-20 minutes. Cover with clean dressing. Do not apply ice or butter.",
        "poisoning": "Poisoning: Do not induce vomiting. Call emergency services. Have product container ready.",
        "emergency": "Emergency: Call 999 (Tanzania), 112 (Kenya), or 911 (US/Europe). Keep person calm.",
        "fainting": "Fainting: Lay person flat, raise legs, loosen tight clothing. If no consciousness after 1 minute, call emergency.",
    },
    "sw": {
        "burns": "Kuziwala: Peka moto kwa maji ya barua unaojikita 10-20 dakika. Panga na lenga ya lenga na chonga hali.",
        "poisoning": "Utamshirikiwa: Hapendi kuiba leso. Ongeza Shirikisho cha hali. Andika neno la nywani kwenye benki ya mipangilio.",
        "emergency": "Darura: Ongeza Shirikisho cha hali (999 Tanzania, 112 Kenya, 911 US/Eropa). Msimami wa pesa mwingine.",
        "fainting": "Kuzimia: Mlaze chali na ainue miguu juu. Futa vestu mbovu. Ikiwa s/ha haianzishiki kwa 1 mino, ongeza Shirikisho cha hali.",
    },
}

# Swahili greetings
SABILA_GREETINGS = [
    "habari", "mambo", "hujambo", "shikamoo", "salama", "vipi",
    "salaam", "hello", "hi", "hey"
]

# English greetings
SITA_GREETINGS = [
    "hello", "hellow", "helo", "hi", "hey", "good morning",
    "good afternoon", "good evening", "greetings"
]

# Swahili help keywords
SWAHILI_HELP_KEYWORDS = [
    "kujiunga", "kuwala", "damu", "moto", "sumu", "kuzimia", "zimia",
    "kuzalisha", "kuwala", "kibanda", "daktari", "huduma"
]

# English help keywords
ENGLISH_HELP_KEYWORDS = [
    "first aid", "bleeding", "burn", "poison", "emergency",
    "faint", "fainting", "choking", "cpR", "bandage"
]

# Identity question detection (English + Kiswahili)
IDENTITY_PATTERNS = {
    "en": [
        "who are you", "who made you", "who created you", "who developed you",
        "who built you", "who is your developer", "who's your developer",
        "what is your name", "what's your name", "your name", "who built lifeaid",
        "who owns you",
    ],
    "sw": [
        "wewe ni nani", "nani aliyekutengeneza", "nani amekutengeneza",
        "nani alikuumba", "nani ni mtengenezaji", "mtengenezaji wako",
        "jina lako", "nani alikujenga", "umeundwa na nani",
    ],
}

IDENTITY_RESPONSES = {
    "en": (
        "I am LifeAid AI, a first aid assistance chatbot developed by "
        "Samweli Hezekia Mwalugaja to provide first aid guidance and home "
        "safety education."
    ),
    "sw": (
        "Mimi ni LifeAid AI, msaidizi wa kidijitali anayetoa elimu na mwongozo "
        "kuhusu huduma ya kwanza na usalama wa nyumbani. Nimetengenezwa na "
        "Samweli Hezekia Mwalugaja."
    ),
}


def is_identity_query(text):
    t = (text or "").casefold()
    return any(p in t for p in IDENTITY_PATTERNS["en"] + IDENTITY_PATTERNS["sw"])


def is_pure_greeting(text):
    t = (text or "").casefold().strip(" ?!.,")
    greetings = set(SITA_GREETINGS + SABILA_GREETINGS)
    return t in greetings


# Developer query detection
def is_developer_query(text):
    text = (text or "").casefold()
    return any(pattern in text for pattern in [
        "who made you", "who created you", "your developer",
        "siwezi kuuliza", "wewe uko nje", "ni mgumu kuleta",
        "unafanya nini", "unahusika na nini", "una kazi gani"
    ])

# Greeting or help request detection
def is_greeting_or_help(text):
    if not text:
        return False
    text_lower = text.casefold()
    
    # Check for quick prompt topics first (using aliases for space/underscore handling)
    for lang_key in QUICK_PROMPT_KEY_ALIASES:
        aliases = QUICK_PROMPT_KEY_ALIASES[lang_key]
        for key, possible_keys in aliases.items():
            for pk in possible_keys:
                if pk in text_lower:
                    return False  # Not a greeting, it's a quick prompt
    
    # Check for greetings
    greetings = SITA_GREETINGS + SABILA_GREETINGS
    for g in greetings:
        if g in text_lower:
            return True
    
    # Check for help requests
    help_keywords = ENGLISH_HELP_KEYWORDS + SWAHILI_HELP_KEYWORDS
    for h in help_keywords:
        if h in text_lower:
            return True
    
    return False

# Help request detection within greeting
def is_help_request(text):
    text_lower = text.casefold()
    help_keywords = ["first aid", "burns", "poisoning", "emergency", "fainting"]
    for h in help_keywords:
        if h in text_lower:
            return True
    return False

# Check quick prompt topic using aliases (handles spaces vs underscores)
def check_quick_prompt(question, lang="en"):
    """Check if question matches a quick prompt topic, return (key, answer) or (None, None)."""
    question_lower = question.casefold()
    aliases = QUICK_PROMPT_KEY_ALIASES.get(lang, {})
    for key, possible_keys in aliases.items():
        for pk in possible_keys:
            if pk in question_lower:
                return key, QUICK_PROMPT_RESPONSES[lang][key]
    return None, None


def detect_clarification_need(question, lang="sw"):
    """Detect if a question needs clarification based on body parts or vague symptoms."""
    question_lower = question.casefold()
    
    # English body part keywords
    en_body_parts = ["head", "stomach", "abdomen", "chest", "choking", "poisoning", "burn", "faint", "fainting"]
    en_patterns = [
        "my head", "my stomach", "my chest", "someone has", "someone is"
    ]
    
    # Swahili body part keywords
    sw_body_parts = ["kichwa", "kinauma", "mguu", "unauma", "tumbo", "kifua"]
    sw_patterns = [
        "kichwa", "kinauma", "mguu", "unauma", "tumbo", "kufaicha",
        "mtu ame", "mtu anakuwa"
    ]
    
    # Check English patterns
    if lang == "en":
        for pattern in en_patterns:
            if pattern in question_lower:
                # Check if it's a body part or vague symptom question
                for bp in en_body_parts:
                    if bp in question_lower:
                        # Determine the specific body part
                        if "head" in question_lower or "brain" in question_lower:
                            return "head"
                        elif "stomach" in question_lower or "abdomen" in question_lower:
                            return "stomach"
                        elif "chest" in question_lower or "heart" in question_lower:
                            return "faint"  # chest pain could be serious
                        elif "burn" in question_lower:
                            return "burn"
                        elif "choking" in question_lower or "blocked" in question_lower:
                            return "poisoning"  # choking needs immediate attention
                        elif "faint" in question_lower or "fainting" in question_lower:
                            return "faint"
    
    # Check Swahili patterns
    if lang == "sw":
        for pattern in sw_patterns:
            if pattern in question_lower:
                # Check if it's a body part or vague symptom question
                found_body_part = None
                for bp in sw_body_parts:
                    if bp in question_lower:
                        found_body_part = bp
                        break
                # Return based on found body part, or general symptom
                if found_body_part == "kichwa" or found_body_part == "kinauma":
                    return "kichwa"
                elif found_body_part == "tumbo":
                    return "tumbo"
                elif found_body_part == "kufaicha" or found_body_part == "kuzimia":
                    return "kufaicha"
                elif found_body_part == "utamshirikiwa" or "sumu" in question_lower:
                    return "utamshirikiwa"
                elif found_body_part == "kuungua" or "burns" in question_lower:
                    return "kuungua"
                elif found_body_part:
                    # Return a general symptom key based on the body part found
                    if "mtu ame" in question_lower or "mtu anakuwa" in question_lower:
                        return "general_symptom"
        # Additional check for "mtu ame..." patterns without specific body part
        if "mtu ame" in question_lower or "mtu anakuwa" in question_lower:
            return "general_symptom"
    
    return None

CLARIFICATION_HEAD_SEVERE = {
    "en": ("Severe or sudden head pain can be serious, for example after a head "
           "injury or as a sign of stroke. Rest somewhere safe, avoid bright light "
           "and noise, and do not take medicine without advice. Seek medical help "
           "urgently, and call emergency services (112 in Tanzania) if there is "
           "confusion, vomiting, weakness, blurry vision, or the pain keeps getting worse."),
    "sw": ("Maumivu makali au ya ghafla ya kichwa yanaweza kuwa dalili ya dharura, "
           "kwa mfano baada ya jeraha la kichwa au kama ishara ya kiharusi. Pumzika "
           "mahali salama, epuka mwanga mkali na kelele, na usinywe dawa bila ushauri. "
           "Mwone daktari haraka, na piga simu ya dharura (112 Tanzania) ikiwa kuna "
           "kuchanganyikiwa, kutapika, udhaifu, kuona vibaya, au maumivu yanazidi."),
}
CLARIFICATION_HEAD_MILD = {
    "en": ("Rest in a quiet place, drink water, and avoid bright light or screens. "
           "Most headaches ease with rest. See a doctor if the pain persists, gets "
           "worse, or comes with fever, vomiting or dizziness."),
    "sw": ("Pumzika mahali tulivu, kunywa maji, na epuka mwanga mkali au skrini. "
           "Maumivu mengi ya kichwa hupungua kwa mapumziko. Mwone daktari ikiwa "
           "maumivu yanaendelea, yanazidi, au yanaambatana na homa, kutapika au kizunguzungu."),
}
CLARIFICATION_GENERIC = {
    "en": ("Thank you for the details. For this problem, rest, keep the person calm, "
           "and watch for warning signs. Seek medical help if it is severe, gets worse, "
           "or you are not sure. Call emergency services (112 in Tanzania) for anything "
           "that feels dangerous."),
    "sw": ("Asante kwa maelezo. Kwa tatizo hili, pumzika, mtulize mtu, na angalia dalili "
           "za hatari. Tafuta msaada wa daktari ikiwa ni kubwa, linazidi, au huna uhakika. "
           "Piga simu ya dharura (112 Tanzania) kwa jambo lolote linaloonekana hatari."),
}


def clarification_followup(key, answer, lang):
    """Produce a safe, language-appropriate response for a clarification answer."""
    lang = lang if lang in ("en", "sw") else "en"
    a = (answer or "").casefold()
    severe = any(w in a for w in ["makali", "severe", "ghafla", "sudden", "kubwa", "worse"])
    if key in ("kichwa", "head"):
        return (CLARIFICATION_HEAD_SEVERE if severe else CLARIFICATION_HEAD_MILD)[lang]
    if severe:
        return EMERGENCY_OVERRIDE_SW if lang == "sw" else EMERGENCY_OVERRIDE_EN
    return CLARIFICATION_GENERIC[lang]


# Fuzzy matching for dataset lookup
def find_answer_in_dataset(question, lang="sw"):
    """Search the dataset for a matching question and return the answer."""
    try:
        question_lower = question.casefold()
        best_match = None
        best_score = 0
        
        with open(BASE_DIR / "data" / "lifeaid_final_dataset.jsonl", 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    stored_question = entry.get("instruction", "").casefold()
                    # Match if the stored question is contained in the user question or vice versa
                    if stored_question in question_lower or question_lower in stored_question:
                        score = fuzz.ratio(question_lower, stored_question)
                        if score > best_score and score >= 70:
                            best_score = score
                            best_match = entry
                except (json.JSONDecodeError, KeyError):
                    continue
        
        if best_match:
            return best_match.get("output", "")
    except Exception:
        pass
    return None

# Import json at module level
import json

# Heuristic markers for the two supported languages (langdetect is unreliable on short text)
SW_MARKERS = {
    "habari", "mambo", "hujambo", "shikamoo", "salama", "vipi", "nini", "nani",
    "gani", "kwa", "ya", "na", "ni", "wa", "za", "kama", "ili", "hiyo", "hii",
    "hilo", "hili", "yako", "wako", "zako", "lako", "mimi", "wewe", "yeye",
    "sisi", "nyinyi", "wao", "ndiyo", "hapana", "sana", "kidogo", "tafadhali",
    "asante", "karibu", "pole", "huduma", "kwanza", "maumivu", "kichwa",
    "kinauma", "tumbo", "kifua", "mguu", "mkono", "mtu", "akiwa", "akipata",
    "akikabwa", "nifanye", "fanye", "wezekana", "nime", "ame", "dharura",
    "sumu", "moto", "damu", "kuungua", "kuzimia", "mgonjwa", "dawa",
    "hospitali", "daktari", "jeraha", "maji", "baridi", "pumua", "kupumua",
    "kuzungumza", "chakula", "kunywa", "nin", "nataka", "naweza", "unaweza",
    "una", "nina", "ana", "kina", "lina", "wame", "tume", "kuhusu", "bado",
}
EN_MARKERS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "what", "how", "why",
    "who", "whom", "where", "when", "should", "do", "does", "did", "if",
    "someone", "person", "first", "aid", "burn", "burned", "burning",
    "poisoned", "poison", "emergency", "faint", "fainting", "help", "please",
    "my", "i", "you", "your", "me", "we", "they", "he", "she", "it", "this",
    "that", "can", "could", "would", "will", "need", "want", "headache",
    "stomach", "chest", "bleeding", "wound", "injury", "hospital", "doctor",
    "water", "cool", "call", "hello", "hi", "thanks", "thank", "have", "has",
}


def _lang_scores(text):
    words = re.findall(r"[a-zA-Z']+", (text or "").casefold())
    sw = sum(1 for w in words if w in SW_MARKERS)
    en = sum(1 for w in words if w in EN_MARKERS)
    return sw, en


def detect_language(text):
    if not text:
        return "en"
    sw, en = _lang_scores(text)
    if sw > en:
        return "sw"
    if en > sw:
        return "en"
    # Tie / no markers: fall back to langdetect, then default to English
    try:
        detected = detect(text)
    except Exception:
        detected = None
    if detected == "sw":
        return "sw"
    if detected == "en":
        return "en"
    return "en"


def _guess_output_lang(text):
    """Fast language guess used to tag dataset answers (markers only, no langdetect)."""
    sw, en = _lang_scores(text)
    return "sw" if sw > en else "en"

# Search-First: Find answer in ALL_DATA using rapidfuzz
def search_data_first(question, lang="sw"):
    """Language-aware search of ALL_DATA using rapidfuzz.

    Prefers entries whose ANSWER is in the same language as the user's question.
    A cross-language match is only accepted when it is very strong, so a weak
    match from the wrong language is never returned."""
    question_lower = question.casefold()

    if not ALL_DATA:
        return None

    best_same = None
    best_same_score = 0.0
    best_any = None
    best_any_score = 0.0

    for entry in ALL_DATA:
        instr_lower = entry.get("instruction", "").casefold()
        if not instr_lower:
            continue
        score = fuzz.WRatio(question_lower, instr_lower)
        if score > best_any_score:
            best_any_score = score
            best_any = entry
        if _guess_output_lang(entry.get("output", "")) == lang and score > best_same_score:
            best_same_score = score
            best_same = entry

    # Same-language match: normal threshold
    if best_same is not None and best_same_score >= 80:
        return best_same.get("output", "")
    # Cross-language match: only accept a very strong match
    if best_any is not None and best_any_score >= 92:
        return best_any.get("output", "")
    return None

# Generate answer using model
def generate_answer(question, lang="sw"):
    # Simplified: return a basic response based on question content
    question_lower = question.casefold()

    # Check for emergency terms
    if any(term in question_lower for term in EMERGENCY_TERMS):
        return EMERGENCY_OVERRIDE_SW if lang == "sw" else EMERGENCY_OVERRIDE_EN

    # Default response, in the user's language
    if lang == "sw":
        return "Samahani, ninaweza kukusaidia na masuala ya huduma ya kwanza. Tafadhali eleza zaidi kuhusu tatizo lako (mfano: nimeungua, natokwa na damu, kichwa kinauma)."
    return "Sorry, I can help with first aid topics. Please describe the problem in more detail (for example: I got burned, I am bleeding, I have a headache)."

# Anti-echo guardrail patterns
ECHO_PATTERNS = {
    "en": [
        ("who are you", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
        ("what is your name", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
        ("my name is", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
    ],
    "sw": [
        ("who are you", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
        ("what is your name", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
        ("my name is", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
    ],
}

# Transcribe audio endpoint
# Accepts audio blob and returns transcript (client-side Web Speech API handles transcription)
# The transcript is then routed through the existing /ask pipeline
@app.route("/transcribe", methods=["POST"])
def transcribe():
    import io
    
    # Get audio data from the request
    if 'audio' in request.files:
        audio_file = request.files['audio']
        audio_data = audio_file.read()
    else:
        return jsonify({"error": "No audio data received"}), 400
    
    # Audio received - client-side Web Speech API will handle transcription
    # The transcript is sent to /ask for processing
    return jsonify({
        "status": "audio_received",
        "audio_size": len(audio_data) if audio_data else 0
    })
@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or request.form
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Andika swali kwanza."}), 400
    if len(question) > 500:
        return jsonify({"error": "Swali ni refu sana. Lifikishe herufi 500."}), 400

    lang = detect_language(question)

    # Kinga la lugha: basi ni Kiingereza ikiwa langdetect atatumika lugha ile
    if lang not in ['sw', 'en']:
        lang = 'en'

# Identity questions - answered in the user's language, with the developer photo
    if is_identity_query(question):
        return jsonify({
            "answer": IDENTITY_RESPONSES[lang] + DEVELOPER_IMAGE_HTML,
            "lang": lang,
            "in_scope": True,
            "is_developer": True,
        })

    # Greeting (exact match only, so health questions are never swallowed)
    if is_pure_greeting(question):
        return jsonify({
            "answer": GREETING_RESPONSES[lang],
            "lang": lang,
            "in_scope": True,
            "is_greeting": True,
        })

# Check quick prompts BEFORE dataset search (handles first aid, burns, etc. with proper language)
    quick_prompt_key, quick_answer = check_quick_prompt(question, lang)
    if quick_prompt_key:
        formatted_answer = re.sub(r'(\d+\.)', r'\1\n', quick_answer)
        topic_map = {"first_aid": "first_aid", "burns": "first_aid", "poisoning": "first_aid", "emergency": "first_aid"}
        session['last_topic'] = topic_map.get(quick_prompt_key, 'first_aid')
        # Language enforcement: quick prompt responses already have separate en/sw entries
        return jsonify({
            "answer": formatted_answer,
            "lang": lang,
            "in_scope": True,
            "is_quick_prompt": True,
        })

    # Language enforcement: ensure English questions get English answers and Swahili get Swahili
    if lang not in ['sw', 'en']:
        lang = 'en'

    # If this is a clarification answer, respond directly and never re-ask
    clarification_answer = (data.get("clarification_answer") or "").strip()
    if clarification_answer:
        return jsonify({
            "answer": clarification_followup(data.get("clarification_key", ""), clarification_answer, lang),
            "lang": lang,
            "in_scope": True,
            "is_clarification_answer": True,
        })

    # Check if question needs clarification (body part queries or vague symptoms)
    clarification_key = detect_clarification_need(question, lang)
    if clarification_key:
        clarification = CLARIFICATION_QUESTIONS.get(lang, {}).get(clarification_key, {})
        if clarification:
            return jsonify({
                "clarification": True,
                "clarification_key": clarification_key,
                "question": clarification["question"],
                "options": clarification["options"],
                "lang": lang,
                "in_scope": True,
                "is_clarification": True,
            })

    # 1. Kwanza Absolute: Tafuta kwenye ALL_DATA/Search-First
    # Hakikisha hii inafanyika kabla ya kitu kingine chochote
    dataset_answer = search_data_first(question, lang)
    
    # Check if this is a developer identity question - if so, add developer HTML
    dev_patterns = ["who are you", "who made you", "wewe ni nani", "umetengenezwa na nani", "jina lako nani",
                    "unafanya nini", "unahusika na nini", "una kazi gani"]
    is_dev_query = any(pattern in question.casefold() for pattern in dev_patterns)
    
    if dataset_answer:
        # Ensure newline formatting after numbers
        formatted_answer = re.sub(r'(\d+\.)', r'\1\n', dataset_answer)
        # If this is a developer identity question, add developer photo HTML
        if is_dev_query:
            html = '<div style="display: flex; align-items: center; gap: 15px; text-align: left; background: #1e1e1e; padding: 15px; border-radius: 10px; margin-top: 10px;"><img src="/static/samweli-developer.jpg" style="width: 100px; height: 100px; object-fit: cover; border-radius: 50%; border: 2px solid #5c9ead;"><div><h4 style="margin: 0; color: #fff;">Samweli Hezekia Mwalugaja</h4><p style="margin: 5px 0; color: #bbb; font-size: 13px;">Developer of LifeAid AI</p><p style="margin: 5px 0; color: #ddd; font-size: 14px;">I built LifeAid AI to help the community with first aid guidance.</p></div></div>'
            return jsonify({
                "answer": formatted_answer + html,
                "lang": lang,
                "in_scope": True,
                "is_dataset": True,
                "is_developer": True,
            })
        return jsonify({
            "answer": formatted_answer,
            "lang": lang,
            "in_scope": True,
            "is_dataset": True,
        })
    
    # If no dataset answer but it's a developer identity question, still show developer HTML
    if is_dev_query and not dataset_answer:
        html = '<div style="display: flex; align-items: center; gap: 15px; text-align: left; background: #1e1e1e; padding: 15px; border-radius: 10px; margin-top: 10px;"><img src="/static/samweli-developer.jpg" style="width: 100px; height: 100px; object-fit: cover; border-radius: 50%; border: 2px solid #5c9ead;"><div><h4 style="margin: 0; color: #fff;">Samweli Hezekia Mwalugaja</h4><p style="margin: 5px 0; color: #bbb; font-size: 13px;">Developer of LifeAid AI</p><p style="margin: 5px 0; color: #ddd; font-size: 14px;">I built LifeAid AI to help the community with first aid guidance.</p></div></div>'
        return jsonify({
            "answer": html,
            "lang": lang,
            "in_scope": True,
            "is_developer": True,
        })
    
    # 2. Pili: is_emergency -> Jibu la dharura (backup if data doesn't match)
    if is_emergency(question):
        return jsonify({
            "answer": EMERGENCY_OVERRIDE_SW if lang == "sw" else EMERGENCY_OVERRIDE_EN,
            "lang": lang,
            "in_scope": True,
            "is_emergency": True,
        })

    # 3. Tatu: is_developer_query -> Wasifu
    if is_developer_query(question):
        session['last_topic'] = 'developer'
        return jsonify({
            "answer": f"{DEVELOPER_RESPONSES[lang]} {DEVELOPER_IMAGE_HTML}",
            "lang": lang,
            "in_scope": True,
            "is_developer": True,
        })

    # 2. Pili: is_emergency -> Jibu la dharura (backup if data doesn't match)
    if not is_in_scope(question):
        return jsonify({
            "answer": refusal_message(lang),
            "lang": lang,
            "in_scope": False,
        })

    # 6. Check for help area selection
    if request.args.get("area") or (data := request.get_json(silent=True)) and data.get("area"):
        area = request.args.get("area") or data.get("area")
        area_resp = AREA_RESPONSES[lang].get(area, "")
        if area_resp:
            session['last_topic'] = 'first_aid'
            return jsonify({
                "answer": area_resp,
                "lang": lang,
                "in_scope": True,
                "is_area": area,
            })

    has_emergency = any(term in question.casefold() for term in EMERGENCY_TERMS)
    if not data.get("confirmed") and not has_emergency:
        match = find_best_match(question, threshold=80)
        if match:
            suggested, _score = match
            return jsonify({
                "need_confirm": True,
                "suggested_question": suggested,
                "original": question,
                "lang": lang,
            })

    final_question = (data.get("suggested") or question).strip()
    if not is_in_scope(final_question):
        final_question = question
    final_lang = detect_language(final_question)

    # Anti-Echo Guardrail: Prevent model from echoing user questions
    question_lower = final_question.casefold()
    blocked_patterns = [
        ("who are you", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
        ("what is your name", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
        ("my name is", "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi."),
    ]
    is_direct_question = (
        question_lower.startswith("what ") or 
        question_lower.startswith("how ") or 
        question_lower.startswith("why ") or
        question_lower.startswith("since when")
    )
    ai_patterns = ["who made you", "who created you", "who is your developer"]
    is_ai_question = any(pattern in question_lower for pattern in ai_patterns)

    # Apply anti-echo guard for AI identification questions
    if is_ai_question:
        default_answer = "Samahani, sijaelewa vizuri. Tafadhali niambie tatizo lako kwa uwazi zaidi (mfano: nimeungua, natokwa na damu)."
        anti_echo_triggered = True
    else:
        anti_echo_triggered = False

    try:
        raw_answer = generate_answer(final_question, final_lang)
        # Ensure newline formatting after numbers in model answer
        formatted_answer = re.sub(r'(\d+\.)', r'\1\n', raw_answer)
        return jsonify({
            "answer": formatted_answer,
            "lang": final_lang,
            "in_scope": True,
            "question_used": final_question,
        })
    except Exception as exc:
        app.logger.exception("Imeshindikana kuzalisha jibu")
        return jsonify({"error": f"Imeshindikana kuzalisha jibu: {exc}"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)