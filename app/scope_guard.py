EMERGENCY_TERMS = {
    # English severe warning signs
    "difficulty breathing", "shortness of breath",
    "unconscious", "passed out", "fainted",
    "severe bleeding", "heavy bleeding",
    "chest pain", "heart attack",
    "seizures", "seizure",
    "severe poisoning", "poisoning symptoms",
    # Swahili severe warning signs
    "kuzunguza mkomo", "kukaa chipatiki", "kuondolewa",
    "kujisikia mkopo", "damu kubwa", "kuvunjika",
    "nyeri la juu", "kuchukua dawa za sumu",
    "kuchukua sumu", "damu la kimwili", "kuamua kuzuia ajali",
    # Original emergency terms
    "kumeza", "meza", "kula", "kunywa", "mbegu", "ubuyu",
    "mti", "mmea", "majani", "chakula", "kitu", "kemikali",
    "sabuni", "dawa", "mchanga", "jiwe", "sarafu", "betri",
    "plastiki", "swallow", "ate", "eaten", "seed", "plant",
    "leaf", "chemical", "soap", "battery", "plastic",
    "kuzimia", "amezimia", "kuinunua", "kupumua", "kuchoka",
    "kudhania", "kujenga", "kuchukulia", "kuondoa",
    "kutofautisha", "kuamua",
}

# Out-of-scope topics that LifeAid AI must politely reject
OUT_OF_SCOPE_TOPICS = {
    "en": [
        "history", "historical", "samweli", "samuel", "past", "background",
        "politics", "political", "president", "election", "government",
        "football", "soccer", "sports", "football match", "game",
        "programming", "coding", "computer", "software", "tech",
        "poem", "poetry", "love", "romance", "dating",
        "joke", "humor", "fun", "story", "tale",
        "weather", "climate", "forecast",
        "religion", "church", " mosque", "bible", "quran",
        "music", "song", "artist", "band",
        "movie", "film", "actor", "celebrity",
        "travel", "vacation", "tourism",
        "food", "recipe", "cooking", "restaurant",
        "car", "vehicle", "driving", "automobile",
        "job", "employment", "salary", "career",
        "finance", "money", "bank", "investment",
        "gambling", "lottery", "betting",
    ],
    "sw": [
        "uchumi", "politiki", "mwongozo", "serikali", "presidenti",
        "pipingwa", "shughuli", "udebi", "athumani",
        "soka", "fuubo", "sportivo", "matafute",
        "kompyuta", "programu", "programming", "coding",
        "poesi", "uliopoi", "upendo", "rwambo",
        "chui", "funny", "sifa", " historia",
        "sikukuu", "ulishair", "sayari",
        "trafiki", "uvutaji", "wahoteli",
        "kichakati", "matumizi", "retawranti",
    ],
}

KEYWORDS = {
    "umia", "jeraha", "jeruhi", "damu", "moto", "sumu", "kuzimia", "zimia",
    "hospitali", "dawa", "ungua", "vunjika", "anguka", "pumua", "kohoa",
    "mezwa", "kunywa", "vuja", "tokwa",
    "huduma ya kwanza", "usalama wa nyumbani", "usalama", "mshtuko", "kuungua",
    "kuvuja", "kumeza", "kutapika", "kupumua", "mapigo", "kifua", "ambulensi",
    "daktari", "dharura", "kuvunja", "mfupa", "kifundo", "mshipa", "bandeji",
    "kujeruhi", "kuzama", "gesi", "umeme", "mafuriko", "radi", "tetemeko",
    "nyoka", "wadudu", "mbu", "nyuki", "kupika", "jiko", "bafu", "mtoto",
    "mzee", "mjamzito", "ulevi", "kizunguzungu", "jasho", "ngozi", "machoni",
    "pua", "meno", "taya", "goti", "bega", "kiwiko", "mgongo", "mbavu",
    "kidole", "nyayo", "kiganja", "kamba", "kisu", "glasi", "sindano",
    "first aid", "bleeding", "blood", "burn", "burns", "poison", "poisoning",
    "faint", "fainting", "emergency", "injur", "injury", "wound", "cut",
    "fracture", "broken", "sprain", "hospital", "doctor", "ambulance",
    "safety", "home safety", "fire", "shock", "choking", "cpr", "bandage",
    "medical", "pain", "bite", "sting", "flood", "earthquake", "electric",
    "child", "elderly", "pregnant", "vomit", "breath", "pulse", "seizure",
    
    # Added for anti-echo and specific body part queries
    "kichwa", "kinauma", "mguu", "unauma", "tumbo", "kifua",
    "anapozimia", "kuzimia", "amezimia",
}

REFUSALS = {
    "sw": "Samahani, mfumo huu unashughulikia Huduma ya Kwanza pekee.",
    "en": "Sorry, this system only handles First Aid.",
}


def is_in_scope(question):
    text = (question or "").casefold()
    if not text.strip():
        return False
    # Check out-of-scope topics first - reject if matches
    for topic in OUT_OF_SCOPE_TOPICS.get("en", []):
        if topic in text:
            return False
    for topic in OUT_OF_SCOPE_TOPICS.get("sw", []):
        if topic in text:
            return False
    if any(term in text for term in EMERGENCY_TERMS):
        return True
    return any(keyword in text for keyword in KEYWORDS)


def is_emergency(text):
    """Check if the text contains emergency-related terms."""
    text = (text or "").casefold()
    return any(term in text for term in EMERGENCY_TERMS)


def refusal_message(lang="sw"):
    return REFUSALS.get(lang, REFUSALS["en"])
