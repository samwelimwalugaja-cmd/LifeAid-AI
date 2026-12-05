import re
from pathlib import Path

import torch
from flask import Flask, jsonify, render_template, request, session
app = Flask(__name__)
app.secret_key = 'lifeaid_secret_key'
from rapidfuzz import fuzz, process
from langdetect import DetectorFactory, detect
from transformers import AutoModelForCausalLM, AutoTokenizer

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

EMERGENCY_OVERRIDE_EN = "This is a medical emergency! Call emergency services immediately (999 in Tanzania, 112 in Kenya). First aid can stabilize the situation until help arrives. For other emergencies, contact local emergency services or seek the nearest medical facility."
EMERGENCY_OVERRIDE_SW = "Ni darura la kigogoro! Ongeza Shirikisho cha hali hii mara kwanza. Futa umaskini (999 Tanzania, 112 Kenya). Kusanywa jinsi la kujiunga cha kwanza inawega ku stabilisha hali hadi wapai. Matibabu ya kimwili au darura mingi: ongeza Shirikisho cha hali au usungi kikubwa wa afya."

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
        "first_aid": "First Aid / Huduma ya Kwanza:\n1. Hakikisha eneo ni salama.\n2. Angalia kama mtu ana fahamu na anapumua.\n3. Piga simu ya dharura (112/114) hali ni mbaya.\n4. Toa msaada kulingana na jeraha.",
        "burns": "Burns / Kuungua:\n1. Weka eneo lililoungua chini ya maji baridi kwa dakika 10-20.\n2. Usitumie barafu, mafuta, au dawa za kienyeji.\n3. Funika kwa kitambaa safi kisichoshikamana.\n4. Nenda hospitalini kama kidonda ni kikubwa.",
        "poisoning": "Poisoning / Sumu:\n1. Usijaribu kutapika.\n2. Usinywe maji wala maziwa.\n3. Nenda hospitalini mara moja.\n4. Chukua kifungashio cha sumu ukienda.",
        "emergency": "Emergency / Dharura:\n1. Piga simu ya dharura (112/114) mara moja.\n2. Toa maelezo ya eneo na hali ya mgonjwa.\n3. Usimwache mgonjwa peke yake.\n4. Fuata maelekezo ya mtaalamu.",
        "fainting": "Fainting / Kuzimia:\n1. Mlaze chali na ainue miguu juu kidogo.\n2. Fungua nguo zilizobana.\n3. Mpe hewa safi.\n4. Kama hajapata fahamu ndani ya dakika moja, piga simu ya dharura.",
    },
    "sw": {
        "first_aid": "Kusanywa Afya ya Kwanza:\n1. Hakikisha eneo ni salama.\n2. Angalia kama mtu ana fahamu na anapumua.\n3. Piga simu ya dharura (112/114) hali ni mbaya.\n4. Toa msaada kulingana na jeraha.",
        "burns": "Kuungua:\n1. Weka eneo lililoungua chini ya maji baridi kwa dakika 10-20.\n2. Usitumie barafu, mafuta, au dawa za kienyeji.\n3. Funika kwa kitambaa safi kisichoshikamana.\n4. Nenda hospitalini kama kidonda ni kikubwa.",
        "poisoning": "Utamshirikiwa:\n1. Usijaribu kutapika.\n2. Usinywe maji wala maziwa.\n3. Nenda hospitalini mara moja.\n4. Chukua kifungashio cha sumu ukienda.",
        "emergency": "Darura:\n1. Piga simu ya dharura (112/114) mara moja.\n2. Toa maelezo ya eneo na hali ya mgonjwa.\n3. Usimwache mgonjwa peke yake.\n4. Fuata maelekezo ya mtaalamu.",
        "fainting": "Kuzimia:\n1. Mlaze chali na ainue miguu juu kidogo.\n2. Fungua nguo zilizobana.\n3. Mpe hewa safi.\n4. Kama hajapata fahamu ndani ya dakika moja, piga simu ya dharura.",
    },
}

# Quick prompt key mappings (with and without underscores/spaces)
QUICK_PROMPT_KEY_ALIASES = {
    "en": {
        "first_aid": ["first aid", "first_aid", "what is first aid"],
        "burns": ["burns", "kuziwala", "what should i do if someone gets burned"],
        "poisoning": ["poisoning", "utumshirikiwa", "what should i do if someone is poisoned"],
        "emergency": ["emergency", "darura", "what should i do in an emergency"],
        "fainting": ["fainting", "kuzimia", "what should i do if someone faints"],
    },
    "sw": {
        "first_aid": ["kusanywa", "first_aid", "huduma ya kwanza ni nini"],
        "burns": ["kuziwala", "kuziwala", "unatumie mtu akipata burns"],
        "poisoning": ["utamshirikiwa", "utumshirikiwa", "unatumie mtu akipata poisoning"],
        "emergency": ["darura", "darura", "unatumie mtu akipata emergency"],
        "fainting": ["kuzimia", "kuzimia", "unatumie mtu akipata fainting"],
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

def detect_language(text):
    if not text:
        return "en"
    try:
        return detect(text)
    except Exception:
        return "en"

# Search-First: Find answer in ALL_DATA using rapidfuzz
def search_data_first(question, lang="sw"):
    """Search the in-memory ALL_DATA for a matching question using rapidfuzz.
    Returns the answer if match score >= 85%, else None."""
    question_lower = question.casefold()
    
    # Extract lowercase instructions and build lookup map
    choices = []
    choices_map = {}
    for entry in ALL_DATA:
        instr_lower = entry.get("instruction", "").casefold()
        choices.append(instr_lower)
        choices_map[instr_lower] = entry
    
    if not choices:
        return None
    
    # Use rapidfuzz process.extractOne for fast matching
    matches = process.extractOne(question_lower, choices, scorer=fuzz.WRatio)
    
    if matches and matches[1] >= 85:
        best_match_lower = matches[0]
        # Look up the entry using the map
        entry = choices_map.get(best_match_lower)
        if entry:
            return entry.get("output", "")
    
    return None

# Generate answer using model
def generate_answer(question, lang="sw"):
    # Simplified: return a basic response based on question content
    question_lower = question.casefold()
    
    # Check for body part queries
    body_parts = ["kichwa", "kinauma", "mguu", "unauma", "tumbo", "kifua"]
    for bp in body_parts:
        if bp in question_lower:
            return f"Regarding {bp}: Please provide more details about your condition for appropriate first aid guidance."
    
    # Check for emergency terms
    if any(term in question_lower for term in EMERGENCY_TERMS):
        return EMERGENCY_OVERRIDE_SW if lang == "sw" else EMERGENCY_OVERRIDE_EN
    
    # Default response
    return "Samahani, ninaweza kukusaidia na masuala ya afya ya kwanza. Tafadhalieleze zaidi kuhusu tatizo lako."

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

# Main ask route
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

    # Specific identity questions - each with separate correct answer, per language
    identity_questions = {
        "sw": {
            "wewe ni nani?": "Mimi ni LifeAid AI, msaidizi wa kidijitali anayetoa elimu na mwongozo kuhusu huduma ya kwanza na usalama wa nyumbani. Nimetengenezwa na Samweli Hezekia Mwalugaja.",
            "nani amekutengeneza?": "Nimetengenezwa na Samweli Hezekia Mwalugaja kwa lengo la kutoa elimu na mwongozo wa huduma ya kwanza na usalama wa nyumbani.",
            "unafanya nini?": "Ninatoa elimu na mwongozo kuhusu huduma ya kwanza na usalama wa nyumbani. Ninaweza kueleza hatua za awali za kusaidia mtu aliyejeruhiwa au anayekabiliwa na dharura.",
            "unahusika na nini?": "Ninahusika na elimu ya huduma ya kwanza, usalama wa nyumbani, kuzuia ajali na mwongozo wa kukabiliana na dharura.",
        },
        "en": {
            "who are you?": "Mimi ni LifeAid AI, msaidizi wa kidijitali anayetoa elimu na mwongozo kuhusu huduma ya kwanza na usalama wa nyumbani. Nimetengenezwa na Samweli Hezekia Mwalugaja.",
            "who made you?": "Nimetengenezwa na Samweli Hezekia Mwalugaja kwa lengo la kutoa elimu na mwongozo wa huduma ya kwanza na usalama wa nyumbani.",
            "what do you do?": "Ninatoa elimu na mwongozo kuhusu huduma ya kwanza na usalama wa nyumbani. Ninaweza kueleza hatua za awali za kusaidia mtu aliyejeruhiwa au anayekabiliwa na dharura.",
            "what is your purpose?": "Ninahusika na elimu ya huduma ya kwanza, usalama wa nyumbani, kuzuia ajali na mwongozo wa kukabiliana na dharura.",
        }
    }
    question_lower = question.casefold()
    if question_lower in identity_questions.get(lang, {}):
        return jsonify({
            "answer": identity_questions[lang][question_lower],
            "lang": lang,
            "in_scope": True,
            "is_developer": True,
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

    # 4. Check quick prompts (using data from ALL_DATA)
    quick_prompt_key, quick_answer = check_quick_prompt(question, lang)
    if quick_prompt_key:
        # Ensure newline formatting after numbers
        formatted_answer = re.sub(r'(\d+\.)', r'\1\n', quick_answer)
        topic_map = {"first_aid": "first_aid", "burns": "first_aid", "poisoning": "first_aid", "emergency": "first_aid"}
        session['last_topic'] = topic_map.get(quick_prompt_key, 'first_aid')
        return jsonify({
            "answer": formatted_answer,
            "lang": lang,
            "in_scope": True,
            "is_quick_prompt": True,
        })

    # 5. SITA: is_in_scope (HAPA NDIPO PALIPOKOSEA KWAMARE is_greeting_ilikuwa kabla)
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