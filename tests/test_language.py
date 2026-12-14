from music_manager.metadata.language import (
    clean_lyrics_text,
    detect_lyrics_language,
    is_english_or_hindi,
)


def test_clean_lyrics_text():
    raw = (
        "[ar: Adele]\n"
        "[ti: Hello]\n"
        "[00:05.12] Hello, it's me\n"
        "[00:10.50] I was wondering if after all these years"
    )
    cleaned = clean_lyrics_text(raw)
    assert "[ar: Adele]" not in cleaned
    assert "[00:05.12]" not in cleaned
    assert "Hello, it's me" in cleaned


def test_english_lyrics_detection():
    english_sample = (
        "[00:12.00] Look at the stars, look how they shine for you\n"
        "[00:18.00] And everything you do, yeah they were all yellow\n"
        "[00:24.00] I came along, I wrote a song for you"
    )
    assert detect_lyrics_language(english_sample) == "en"
    assert is_english_or_hindi(english_sample) is True


def test_hindi_devanagari_lyrics_detection():
    hindi_sample = (
        "[00:10.00] केसरिया तेरा इश्क़ है पिया\n"
        "[00:15.00] रंग जाऊं जो मैं हाथ लगाऊं\n"
        "[00:20.00] दिन बीते सारा तेरी फ़िक्र में"
    )
    assert detect_lyrics_language(hindi_sample) == "hi"
    assert is_english_or_hindi(hindi_sample) is True


def test_hindi_romanized_hinglish_lyrics_detection():
    hinglish_sample = (
        "[00:15.00] Tu hi meri shab hai subha hai\n"
        "[00:20.00] Tu hi din hai mera\n"
        "[00:25.00] Tu mera dil tu meri jaan hai"
    )
    assert detect_lyrics_language(hinglish_sample) == "hi"
    assert is_english_or_hindi(hinglish_sample) is True


def test_hindi_romanized_another_sample():
    sample = (
        "[00:05.00] Tere bina jiya jaye na\n"
        "[00:10.00] Bin tere kya hai jeena\n"
        "[00:15.00] Humko toh bas tera saath chahiye"
    )
    assert detect_lyrics_language(sample) == "hi"
    assert is_english_or_hindi(sample) is True


def test_spanish_lyrics_rejection():
    spanish_sample = (
        "[00:10.00] Despacito quiero respirar tu cuello despacito\n"
        "[00:15.00] Deja que te diga cosas al oido\n"
        "[00:20.00] Para que te acuerdes si no estas conmigo"
    )
    assert detect_lyrics_language(spanish_sample) == "other"
    assert is_english_or_hindi(spanish_sample) is False


def test_french_lyrics_rejection():
    french_sample = (
        "[00:10.00] Je ne veux pas travailler\n"
        "[00:15.00] Je ne veux pas dejeuner\n"
        "[00:20.00] Je veux seulement oublier et puis je fume"
    )
    assert detect_lyrics_language(french_sample) == "other"
    assert is_english_or_hindi(french_sample) is False


def test_german_lyrics_rejection():
    german_sample = (
        "[00:10.00] Du hast mich gefragt\n"
        "[00:15.00] Und ich hab nichts gesagt"
    )
    assert detect_lyrics_language(german_sample) == "other"
    assert is_english_or_hindi(german_sample) is False


def test_russian_lyrics_rejection():
    russian_sample = "[00:10.00] Я помню чудное мгновенье передо мной явилась ты"
    assert detect_lyrics_language(russian_sample) == "other"
    assert is_english_or_hindi(russian_sample) is False


def test_japanese_lyrics_rejection():
    japanese_sample = "[00:10.00] さよならの前に君に伝えたいことがある"
    assert detect_lyrics_language(japanese_sample) == "other"
    assert is_english_or_hindi(japanese_sample) is False


def test_short_and_empty_lyrics():
    assert is_english_or_hindi("") is False
    assert is_english_or_hindi(None) is False
    assert is_english_or_hindi("[00:01.00] Test") is True
