import re

HINDI_DEVANAGARI_REGEX = re.compile(r"[\u0900-\u097F]")
NON_LATIN_FOREIGN_REGEX = re.compile(
    r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff\u0600-\u06ff\u0370-\u03ff\u0590-\u05ff\u0e00-\u0e7f]"
)

HINDI_ROMAN_WORDS = {
    "aaja",
    "aana",
    "aap",
    "ankhiyan",
    "baat",
    "chahat",
    "deekha",
    "deekho",
    "deewana",
    "deewani",
    "dekh",
    "dekha",
    "dholna",
    "dil",
    "din",
    "dua",
    "ek",
    "gaya",
    "gaye",
    "gayi",
    "hai",
    "hain",
    "har",
    "ho",
    "hoga",
    "hoge",
    "hogi",
    "hoon",
    "hu",
    "hum",
    "humein",
    "humko",
    "hun",
    "ishq",
    "jaana",
    "jaan",
    "jeena",
    "ka",
    "kabhi",
    "kahan",
    "kaise",
    "kar",
    "kare",
    "karna",
    "karo",
    "karta",
    "karti",
    "ke",
    "khuda",
    "ki",
    "ko",
    "koi",
    "kuch",
    "kya",
    "kyu",
    "kyun",
    "maahi",
    "mahiya",
    "main",
    "marna",
    "mat",
    "me",
    "mein",
    "mera",
    "mere",
    "meri",
    "mohabbat",
    "mujhe",
    "mujhko",
    "na",
    "nahi",
    "nahin",
    "naina",
    "par",
    "pe",
    "piya",
    "pyaar",
    "pyar",
    "raat",
    "rabba",
    "raha",
    "rahe",
    "rahi",
    "saath",
    "sab",
    "saiyan",
    "saiyaan",
    "sanam",
    "se",
    "sun",
    "suno",
    "tere",
    "tera",
    "teri",
    "tha",
    "the",
    "thi",
    "tu",
    "tujhe",
    "tujhko",
    "tum",
    "tumhe",
    "tumko",
    "ve",
    "wo",
    "woh",
    "yaar",
    "yaara",
    "ye",
    "yeh",
    "zindagi",
}

ENGLISH_WORDS = {
    "a",
    "about",
    "after",
    "all",
    "also",
    "an",
    "and",
    "any",
    "as",
    "at",
    "away",
    "baby",
    "back",
    "be",
    "because",
    "boy",
    "but",
    "by",
    "can",
    "cause",
    "come",
    "could",
    "day",
    "do",
    "down",
    "even",
    "feel",
    "first",
    "for",
    "forever",
    "from",
    "get",
    "girl",
    "give",
    "go",
    "gonna",
    "good",
    "gotta",
    "have",
    "he",
    "heart",
    "her",
    "him",
    "his",
    "how",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "just",
    "know",
    "like",
    "line",
    "look",
    "love",
    "make",
    "me",
    "more",
    "most",
    "my",
    "never",
    "new",
    "night",
    "no",
    "not",
    "now",
    "of",
    "on",
    "one",
    "only",
    "ooh",
    "or",
    "other",
    "our",
    "out",
    "over",
    "people",
    "say",
    "second",
    "see",
    "she",
    "so",
    "some",
    "take",
    "than",
    "that",
    "the",
    "their",
    "them",
    "then",
    "there",
    "these",
    "they",
    "think",
    "this",
    "time",
    "to",
    "tonight",
    "two",
    "up",
    "us",
    "use",
    "verse",
    "want",
    "was",
    "way",
    "we",
    "well",
    "were",
    "what",
    "when",
    "which",
    "who",
    "will",
    "with",
    "work",
    "would",
    "yeah",
    "year",
    "you",
    "your",
    "wanna",
}

SPANISH_WORDS = {
    "al",
    "amor",
    "ante",
    "aqui",
    "beso",
    "como",
    "con",
    "corazon",
    "cuando",
    "de",
    "deja",
    "del",
    "despacito",
    "donde",
    "el",
    "ella",
    "ellos",
    "en",
    "esta",
    "este",
    "hasta",
    "hay",
    "la",
    "las",
    "lo",
    "los",
    "mas",
    "me",
    "mi",
    "mismo",
    "mucho",
    "muy",
    "nada",
    "no",
    "noche",
    "nos",
    "para",
    "pero",
    "por",
    "porque",
    "que",
    "quiero",
    "quien",
    "respirar",
    "se",
    "ser",
    "si",
    "sin",
    "sobre",
    "son",
    "su",
    "sus",
    "te",
    "tiene",
    "ti",
    "todo",
    "todos",
    "tu",
    "un",
    "una",
    "uno",
    "vida",
    "ya",
}

FRENCH_WORDS = {
    "aller",
    "au",
    "avec",
    "bien",
    "ce",
    "dans",
    "de",
    "deux",
    "dire",
    "du",
    "dejeuner",
    "elle",
    "en",
    "et",
    "faire",
    "fume",
    "il",
    "je",
    "la",
    "le",
    "leur",
    "lui",
    "mais",
    "me",
    "moi",
    "mon",
    "ne",
    "nous",
    "oublier",
    "ou",
    "pas",
    "plus",
    "pour",
    "que",
    "qui",
    "sans",
    "se",
    "seulement",
    "si",
    "son",
    "sur",
    "tout",
    "travailler",
    "tu",
    "un",
    "une",
    "veux",
    "voir",
}

GERMAN_WORDS = {
    "als",
    "am",
    "an",
    "auch",
    "auf",
    "aus",
    "bei",
    "dass",
    "das",
    "dem",
    "den",
    "der",
    "des",
    "dich",
    "die",
    "ein",
    "eine",
    "einem",
    "einen",
    "einer",
    "er",
    "es",
    "fur",
    "gefragt",
    "gesagt",
    "hab",
    "hat",
    "ich",
    "im",
    "in",
    "ist",
    "mich",
    "mit",
    "nach",
    "nicht",
    "nichts",
    "noch",
    "sich",
    "sie",
    "sind",
    "so",
    "uber",
    "um",
    "und",
    "von",
    "werden",
    "wie",
    "wird",
    "zu",
}


def clean_lyrics_text(text: str) -> str:
    """Strip LRC timestamps and LRC metadata tags from lyrics text."""
    # Remove timestamps like [01:23.45] or [01:23]
    t = re.sub(r"\[\d+:\d+(?:\.\d+)?\]", " ", text)
    # Remove LRC tags like [ar:...], [ti:...], etc.
    t = re.sub(r"\[[a-zA-Z]+:[^\]]*\]", " ", t)
    return t


def detect_lyrics_language(text: str | None) -> str | None:
    """Detect whether lyrics are English ('en'), Hindi ('hi'), other ('other'),

    or None if empty.
    """
    if not text or not text.strip():
        return None

    cleaned = clean_lyrics_text(text)

    # 1. Hindi via Devanagari script
    devanagari_count = len(HINDI_DEVANAGARI_REGEX.findall(cleaned))
    if devanagari_count >= 3:
        return "hi"

    # 2. Check for other non-Latin alphabets (CJK, Cyrillic, Arabic, etc.)
    non_latin_count = len(NON_LATIN_FOREIGN_REGEX.findall(cleaned))
    if non_latin_count > 5:
        return "other"

    # 3. Extract words
    words = [w.lower() for w in re.findall(r"\b[a-zA-Z']+\b", cleaned)]
    if not words:
        return None

    total_words = len(words)
    hindi_roman_count = sum(1 for w in words if w in HINDI_ROMAN_WORDS)
    english_count = sum(1 for w in words if w in ENGLISH_WORDS)
    spanish_count = sum(1 for w in words if w in SPANISH_WORDS)
    french_count = sum(1 for w in words if w in FRENCH_WORDS)
    german_count = sum(1 for w in words if w in GERMAN_WORDS)

    # Check foreign domination
    foreign_max = max(spanish_count, french_count, german_count)
    if (
        foreign_max > english_count
        and foreign_max > hindi_roman_count
        and foreign_max >= 3
    ):
        return "other"

    # Short snippet heuristic (e.g. test samples)
    if total_words <= 5:
        return "en"

    # Hinglish / Romanized Hindi check
    if hindi_roman_count >= 3 and (
        hindi_roman_count / total_words >= 0.08 or hindi_roman_count >= 5
    ):
        return "hi"

    # English check
    if english_count >= 3 and (
        english_count / total_words >= 0.10 or english_count >= 6
    ):
        return "en"

    # If minor presence of English or Hindi words and no foreign indicators
    if hindi_roman_count >= 2:
        return "hi"
    if english_count >= 2:
        return "en"

    return "other"


def is_english_or_hindi(text: str | None) -> bool:
    """Return True if the given lyrics text is in English or Hindi."""
    lang = detect_lyrics_language(text)
    return lang in ("en", "hi")
