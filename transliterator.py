# -*- coding: utf-8 -*-
"""
O'zbek alifbosi transliterator va intellektual token filtri.
URL, domen, email, fayl yo'li, dasturlash identifikatorlari va parol/kodlarni buzmasdan,
faqat haqiqiy matn so'zlarini xatosiz o'giradi.

Namangan davlat pedagogika instituti
Raqamli ta'lim texnologiyalari markazi (NamDPI RTTM)
"""

import re

# Standart tutuq belgilari va apostroflar
APOSTROPHES = ("'", "ʻ", "ʼ", "`", "‘", "’")
APO_SET = set(APOSTROPHES)

VOWELS_LATIN = set("aeiouAEIOUöÖ")
VOWELS_CYRILLIC = set("аеёиоуэюяўАЕЁИОУЭЮЯЎ")

LEADING_WRAPPERS = set("\"'‘’“”«([{-–—")
TRAILING_WRAPPERS = set("\"'‘’“”»)]}.,!?;:-–—…")

# Texnik prefikslar va kalit so'zlar (hech qachon o'girilmasligi shart)
SKIP_EXACT_LOWER = {
    "http", "https", "ftp", "ftps", "sftp", "ssh", "mailto", "tel", "file",
    "www", "localhost", "com", "org", "net", "edu", "gov", "mil", "int",
    "uz", "ru", "en", "io", "ai", "dev", "app", "me", "tv", "co", "info", "biz",
}

# URL, email, fayl yo'li yoki texnik kod belgilari
_RE_URL_OR_PATH = re.compile(
    r"(?:://|\\\\|@[A-Za-z0-9_]|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+|^[A-Za-z]:[\\/]|[/\\])"
)
# Domen yoki fayl nomi: namspi.uz, shahar-ses.uz, index.html, main.py, hisobot.docx
_RE_DOMAIN_OR_FILE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]*\.[A-Za-z]{2,12}(?:[/?#].*)?$"
)
# Harf va raqam chiziqchasiz yopishib kelgan kod/versiya/parol: v2.1.0, sha256, Qwerty12, x64
_RE_ALNUM_GLUED = re.compile(r"(?:[A-Za-z]+\d+|\d+[A-Za-z]+)")


def is_upper_first(word: str) -> bool:
    return len(word) > 0 and word[0].isupper()


def is_all_upper(word: str) -> bool:
    letters = [ch for ch in word if ch.isalpha()]
    return len(letters) > 1 and all(ch.isupper() for ch in letters)


def should_skip_token(token: str) -> bool:
    """
    Token URL, domen, email, @username, fayl nomi, fayl yo'li, snake_case kod
    yoki texnik identifikator bo'lsa True qaytaradi (o'girilmaydi).
    """
    if not token:
        return True

    stripped = token.strip()
    if not stripped or len(stripped) > 80:
        return True

    # Hech qanday harf yo'q bo'lsa (faqat son va belgilar)
    if not any(ch.isalpha() for ch in stripped):
        return True

    # @mention, #kod?, URL, Windows/Linux path, snake_case
    if (
        "@" in stripped
        or "_" in stripped
        or "://" in stripped
        or "\\" in stripped
        or "/" in stripped
        or _RE_URL_OR_PATH.search(stripped)
    ):
        return True

    # Tashqi qavs/qo'shtirnoq/tinish belgilarini vaqtincha yechib tekshiramiz
    core = stripped.strip("\"'‘’“”«»()[]{}")
    core_no_end_punct = core.rstrip(".,!?;:")

    if not core_no_end_punct:
        return True

    low = core_no_end_punct.lower()
    if low in SKIP_EXACT_LOWER or low.startswith(("www.", "http:", "https:", "ftp:", "mailto:")):
        return True

    # Windows disk harfi: C:, D:, I:
    if len(core) == 2 and core[1] == ":" and core[0].isascii() and core[0].isalpha():
        return True

    # Domen yoki fayl kengaytmasi: shahar.uz, shahar-ses.uz, fayl.pdf, a.b.c
    if _RE_DOMAIN_OR_FILE.match(core_no_end_punct):
        return True

    # Ichida nuqta yoki ikki nuqta bilan ajralgan identifikator (os.path, std::vector)
    if "." in core_no_end_punct or ":" in core_no_end_punct:
        return True

    # O'zbek lotin alifbosida 'w' harfi yo'q (www, web, windows, word, wifi, whatsapp)
    if "w" in low:
        return True

    # Chiziqcha bilan ajralgan qismlarni tekshiramiz:
    # '2026-yil' -> ['2026', 'yil'] (ruxsat!), 'v2-beta' yoki 'Qwerty12' -> (skip!)
    for part in core_no_end_punct.split("-"):
        if _RE_ALNUM_GLUED.search(part):
            return True

    return False


def _split_wrappers(token: str):
    """
    So'z atrofidagi qo'shtirnoq, qavs va yakuniy tinish belgilarini ajratadi.
    Masalan:
      '"elektr"'  -> ('"', 'elektr', '"')
      "'o'zbek'"  -> ("'", "o'zbek", "'")
      '(shahar).' -> ('(', 'shahar', ').')
      "o'quv"     -> ('', "o'quv", '')
    Ehtiyot chorasi: so'z oxiridagi o', g' apostrofini yakuniy qo'shtirnoq deb yulib olmaydi!
    """
    n = len(token)
    start = 0
    while start < n and token[start] in LEADING_WRAPPERS:
        start += 1

    has_open_apo = start > 0 and token[start - 1] in APO_SET
    closed_apo_peeled = False

    end = n
    while end > start and token[end - 1] in TRAILING_WRAPPERS:
        ch = token[end - 1]
        if ch in APO_SET:
            if end - 2 >= start and token[end - 2] in ("o", "O", "g", "G"):
                if not has_open_apo or closed_apo_peeled:
                    break
            closed_apo_peeled = True
        end -= 1

    return token[:start], token[start:end], token[end:]


def latin_to_cyrillic(text: str) -> str:
    """Lotin yoki Yangi Lotin yozuvidan O'zbek Kirill yozuviga o'giradi."""
    if not text:
        return text

    # Maxsus holatlar: Is'hoq / s'h -> сҳ (sh -> ш bo'lib ketmasligi uchun)
    res = text
    for apo in APOSTROPHES:
        res = res.replace(f"S{apo}H", "СҲ")
        res = res.replace(f"S{apo}h", "Сҳ")
        res = res.replace(f"s{apo}h", "сҳ")

    # MUHIM TARTIB: o' / g' birikmalari ALBATTA 'yo' dan OLDIN o'girilishi shart!
    # Aks holda "yo'l" -> "ёъл" bo'lib ketadi ("йўл" o'rniga)!
    compound_rules = [
        ("ö", "ў"), ("Ö", "Ў"),
        ("ğ", "ғ"), ("Ğ", "Ғ"),
        ("ş", "ш"), ("Ş", "Ш"),
        ("ç", "ч"), ("Ç", "Ч"),
    ]
    for apo in APOSTROPHES:
        compound_rules.extend([
            (f"o{apo}", "ў"), (f"O{apo}", "Ў"),
            (f"g{apo}", "ғ"), (f"G{apo}", "Ғ"),
        ])

    compound_rules.extend([
        ("sh", "ш"), ("Sh", "Ш"), ("SH", "Ш"),
        ("ch", "ч"), ("Ch", "Ч"), ("CH", "Ч"),
        ("yo", "ё"), ("Yo", "Ё"), ("YO", "Ё"),
        ("yu", "ю"), ("Yu", "Ю"), ("YU", "Ю"),
        ("ya", "я"), ("Ya", "Я"), ("YA", "Я"),
        ("ye", "е"), ("Ye", "Е"), ("YE", "Е"),
        ("ts", "ц"), ("Ts", "Ц"), ("TS", "Ц"),
    ])

    single_map = {
        "a": "а", "A": "А",
        "b": "б", "B": "Б",
        "d": "д", "D": "Д",
        "f": "ф", "F": "Ф",
        "g": "г", "G": "Г",
        "h": "ҳ", "H": "Ҳ",
        "i": "и", "I": "И",
        "j": "ж", "J": "Ж",
        "k": "к", "K": "К",
        "l": "л", "L": "Л",
        "m": "м", "M": "М",
        "n": "н", "N": "Н",
        "o": "о", "O": "О",
        "p": "п", "P": "П",
        "q": "қ", "Q": "Қ",
        "r": "р", "R": "Р",
        "s": "с", "S": "С",
        "t": "т", "T": "Т",
        "u": "у", "U": "У",
        "v": "в", "V": "В",
        "x": "х", "X": "Х",
        "y": "й", "Y": "Й",
        "z": "з", "Z": "З",
    }

    words = re.split(r"(\s+|[^\wʻʼ'`‘’]+)", res)
    converted_words = []

    for w in words:
        if not w or re.match(r"^\s+$", w) or re.match(r"^[^\wʻʼ'`‘’]+$", w):
            converted_words.append(w)
            continue

        all_up = is_all_upper(w)
        cur = w
        for pat, rep in compound_rules:
            cur = cur.replace(pat, rep)

        chars = list(cur)
        for i, ch in enumerate(chars):
            if ch in ("e", "E"):
                is_cap = (ch == "E")
                if i == 0:
                    chars[i] = "Э" if is_cap else "э"
                else:
                    prev_char = chars[i - 1]
                    if prev_char.lower() in ("a", "e", "o", "u", "i", "ў", "ö", "а", "е", "о", "у", "и", "э"):
                        chars[i] = "Э" if is_cap else "э"
                    else:
                        chars[i] = "Е" if is_cap else "е"
        cur = "".join(chars)

        res_chars = []
        n_cur = len(cur)
        for idx, ch in enumerate(cur):
            if ch in single_map:
                res_chars.append(single_map[ch])
            elif ch in APO_SET:
                # Faqat so'z ichidagi tutuq belgisigina 'ъ' ga aylanadi
                if 0 < idx < n_cur - 1:
                    res_chars.append("ъ")
                else:
                    res_chars.append(ch)
            else:
                res_chars.append(ch)

        w_converted = "".join(res_chars)
        if all_up:
            w_converted = w_converted.upper()

        converted_words.append(w_converted)

    return "".join(converted_words)


def latin_to_new_latin(text: str) -> str:
    """Standart Lotin yoki Kirill yozuvidan Yangi O'zbek Lotiniga o'giradi (Ö, Ğ, Ş, Ç)."""
    if not text:
        return text

    all_upper = is_all_upper(text)
    res = text

    # Maxsus holat: Исҳоқ -> Is'hoq
    res = res.replace("СҲ", "S'H").replace("Сҳ", "S'h").replace("сҳ", "s'h")

    # 1. Standart Lotin birikmalarini Yangi Lotinga almashtirish:
    res = res.replace("SH", "Ş").replace("Sh", "Ş").replace("sh", "ş")
    res = res.replace("CH", "Ç").replace("Ch", "Ç").replace("ch", "ç")

    for apo in APOSTROPHES:
        res = res.replace(f"o{apo}", "ö").replace(f"O{apo}", "Ö")
        res = res.replace(f"g{apo}", "ğ").replace(f"G{apo}", "Ğ")

    # 2. Kirill harflarini Yangi Lotinga almashtirish:
    cyr_to_new = {
        "ш": "ş", "Ш": "Ş",
        "ч": "ç", "Ч": "Ç",
        "ў": "ö", "Ў": "Ö",
        "ғ": "ğ", "Ғ": "Ğ",
        "қ": "q", "Қ": "Q",
        "ҳ": "h", "Ҳ": "H",
        "х": "x", "Х": "X",
        "ж": "j", "Ж": "J",
        "ц": "ts", "Ц": "TS" if all_upper else "Ts",
        "ё": "yo", "Ё": "YO" if all_upper else "Yo",
        "ю": "yu", "Ю": "YU" if all_upper else "Yu",
        "я": "ya", "Я": "YA" if all_upper else "Ya",
        "щ": "ş", "Щ": "Ş",
        "ы": "i", "Ы": "I",
        "э": "e", "Э": "E",
        "а": "a", "А": "A",
        "б": "b", "Б": "B",
        "в": "v", "В": "V",
        "г": "g", "Г": "G",
        "д": "d", "Д": "D",
        "з": "z", "З": "Z",
        "и": "i", "И": "I",
        "й": "y", "Й": "Y",
        "к": "k", "К": "K",
        "л": "l", "Л": "L",
        "м": "m", "М": "M",
        "н": "n", "Н": "N",
        "о": "o", "О": "O",
        "п": "p", "П": "P",
        "р": "r", "Р": "R",
        "с": "s", "С": "S",
        "т": "t", "Т": "T",
        "у": "u", "У": "U",
        "ф": "f", "Ф": "F",
        "ъ": "ʼ", "Ъ": "ʼ",
        "ь": "", "Ь": "",
    }

    chars = list(res)
    for i, ch in enumerate(chars):
        if ch in ("е", "Е"):
            is_cap = (ch == "Е")
            if is_cap and all_upper:
                ye_val, e_val = "YE", "E"
            elif is_cap:
                ye_val, e_val = "Ye", "E"
            else:
                ye_val, e_val = "ye", "e"

            if i == 0 or chars[i - 1] in " \t\n\r\"'([{-":
                chars[i] = ye_val
            elif chars[i - 1].lower() in VOWELS_CYRILLIC:
                chars[i] = ye_val
            else:
                chars[i] = e_val
        elif ch in cyr_to_new:
            chars[i] = cyr_to_new[ch]

    res = "".join(chars)
    if all_upper:
        res = res.upper()
    return res


def cyrillic_to_latin(text: str) -> str:
    """Kirill yoki Yangi Lotin yozuvidan Standart 1995 O'zbek Lotiniga o'giradi."""
    if not text:
        return text

    all_upper = is_all_upper(text)
    res = text

    res = res.replace("СҲ", "S'H").replace("Сҳ", "S'h").replace("сҳ", "s'h")

    # Standart o' / g' larni ham rasmiy Oʻ / Gʻ (U+02BB) shakliga keltiramiz
    for apo in ("'", "`", "‘", "’", "ʼ"):
        res = res.replace(f"o{apo}", "oʻ").replace(f"O{apo}", "Oʻ")
        res = res.replace(f"g{apo}", "gʻ").replace(f"G{apo}", "Gʻ")

    sh_val = "SH" if all_upper else "Sh"
    ch_val = "CH" if all_upper else "Ch"
    yo_val = "YO" if all_upper else "Yo"
    yu_val = "YU" if all_upper else "Yu"
    ya_val = "YA" if all_upper else "Ya"
    ts_val = "TS" if all_upper else "Ts"

    cyr_to_lat = {
        "ш": "sh", "Ш": sh_val,
        "ч": "ch", "Ч": ch_val,
        "ў": "oʻ", "Ў": "Oʻ",
        "ғ": "gʻ", "Ғ": "Gʻ",
        "қ": "q", "Қ": "Q",
        "ҳ": "h", "Ҳ": "H",
        "х": "x", "Х": "X",
        "ж": "j", "Ж": "J",
        "ц": "ts", "Ц": ts_val,
        "ё": "yo", "Ё": yo_val,
        "ю": "yu", "Ю": yu_val,
        "я": "ya", "Я": ya_val,
        "щ": "sh", "Щ": sh_val,
        "ы": "i", "Ы": "I",
        "э": "e", "Э": "E",
        "а": "a", "А": "A",
        "б": "b", "Б": "B",
        "в": "v", "В": "V",
        "г": "g", "Г": "G",
        "д": "d", "Д": "D",
        "з": "z", "З": "Z",
        "и": "i", "И": "I",
        "й": "y", "Й": "Y",
        "к": "k", "К": "K",
        "л": "l", "Л": "L",
        "м": "m", "М": "M",
        "н": "n", "Н": "N",
        "о": "o", "О": "O",
        "п": "p", "П": "P",
        "р": "r", "Р": "R",
        "с": "s", "С": "S",
        "т": "t", "Т": "T",
        "у": "u", "У": "U",
        "ф": "f", "Ф": "F",
        "ъ": "ʼ", "Ъ": "ʼ",
        "ь": "", "Ь": "",
        "ö": "oʻ", "Ö": "Oʻ",
        "ğ": "gʻ", "Ğ": "Gʻ",
        "ş": "sh", "Ş": sh_val,
        "ç": "ch", "Ç": ch_val,
    }

    chars = list(res)
    for i, ch in enumerate(chars):
        if ch in ("е", "Е"):
            is_cap = (ch == "Е")
            if is_cap and all_upper:
                ye_val, e_val = "YE", "E"
            elif is_cap:
                ye_val, e_val = "Ye", "E"
            else:
                ye_val, e_val = "ye", "e"

            if i == 0 or chars[i - 1] in " \t\n\r\"'([{-":
                chars[i] = ye_val
            elif chars[i - 1].lower() in VOWELS_CYRILLIC:
                chars[i] = ye_val
            else:
                chars[i] = e_val
        elif ch in cyr_to_lat:
            chars[i] = cyr_to_lat[ch]

    res = "".join(chars)
    if all_upper:
        res = res.upper()
    return res


def _convert_core(core: str, mode: str) -> str:
    if not core:
        return core
    if mode == "kril":
        return latin_to_cyrillic(core)
    elif mode == "yangi":
        return latin_to_new_latin(core)
    elif mode == "lotin":
        return cyrillic_to_latin(core)
    return core


def convert_word(word: str, mode: str) -> str:
    """
    Tokenni xavfsiz tahlil qilib o'giradi:
      - URL, domen, email, fayl nomi/yo'li, kod va parollarni O'ZGARTIRMAYDI.
      - Tashqi qavs, qo'shtirnoq va tinish belgilarini buzmasdan ichki so'zni o'giradi.
      - Chiziqchali so'zlarni (o'quv-uslubiy, 2026-yil) to'g'ri o'giradi.
    """
    if not word or mode == "off":
        return word

    if should_skip_token(word):
        return word

    prefix, core, suffix = _split_wrappers(word)
    if not core or not any(ch.isalpha() for ch in core):
        return word

    # Chiziqchali qo'shma so'zlar: "o'quv-uslubiy", "2026-yil"
    if "-" in core:
        parts = core.split("-")
        conv_parts = [
            _convert_core(p, mode) if any(c.isalpha() for c in p) else p
            for p in parts
        ]
        return prefix + "-".join(conv_parts) + suffix

    return prefix + _convert_core(core, mode) + suffix


def compute_diff_replacement(raw: str, converted: str):
    """
    Faqat o'zgargan oxirgi qismnigina o'chirib yozish uchun (common prefix optimization):
      raw = '"kelishuv"', converted = '"kelişuv"'
      -> backspaces = 5 ('shuv"'), new_suffix = 'şuv"'
    Natijada ochuvchi qo'shtirnoq/qavs va o'zgarmagan bosh harflar qayta o'chirilmaydi!
    """
    if raw == converted:
        return 0, ""
    common = 0
    limit = min(len(raw), len(converted))
    while common < limit and raw[common] == converted[common]:
        common += 1
    return len(raw) - common, converted[common:]
