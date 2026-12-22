"""Text normalisation for search. → D16"""

import re
import unicodedata


def normalise(value: str) -> str:
    """Lowercase and strip diacritics.

    Applied to both the stored search text and the query, so `Grosse` finds
    `Große` and `cafe` finds `café`. Done in Python rather than by the
    database, because SQLite and PostgreSQL offer nothing comparable that
    behaves the same way on both.
    """
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def build_search_text(*parts: str | list[str] | None) -> str:
    """The haystack for one term entry.

    Covers every designation and the definition, as `REQUIREMENTS.md`
    requires. Maintained on write: searching across child rows is not
    portable between the two backends, and normalising at query
    time would rule out using an index later.
    """
    pieces: list[str] = []

    for part in parts:
        if part is None:
            continue
        if isinstance(part, list):
            pieces.extend(str(item) for item in part)
        else:
            pieces.append(str(part))

    return normalise(" ".join(piece for piece in pieces if piece))


#: What separates words in a query. A hyphen counts, so `Kaffee-Mühle` is
#: looked up as two words and also finds the closed compound.
_SEPARATORS = re.compile(r"[\s,;/\-\u2010\u2011\u2013]+")

#: German and English inflectional endings, longest first.
_ENDINGS = ("ern", "em", "en", "er", "es", "e", "n", "s")
#: What has to remain after cutting an ending. Shorter stems match too much:
#: `Kanne` cut to `kann` would find every definition with the verb in it.
_MINIMUM_STEM = 5

_TRANSCRIPTIONS = {"ä": "ae", "ö": "oe", "ü": "ue"}


def stem(word: str) -> str:
    """Cut one inflectional ending from a normalised word, if enough remains.

    `kaffeemuhlen` becomes `kaffeemuhl`, which every form of the word
    contains. Not a linguistic stemmer — just enough that a plural or a
    genitive finds the entry, the same way on both databases. → D16
    """
    for ending in _ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= _MINIMUM_STEM:
            return word[: -len(ending)]
    return word


def _spellings(word: str) -> set[str]:
    """The normalised forms one typed word may be stored as.

    Umlauts are stored without their dots, so `muehle` has to be tried as
    `muhle` — and `Mühle` as `muehle`, for entries that were typed that way.
    """
    plain = normalise(word)
    transcribed = unicodedata.normalize("NFC", word.lower())
    folded = plain
    for umlaut, letters in _TRANSCRIPTIONS.items():
        transcribed = transcribed.replace(umlaut, letters)
        folded = folded.replace(letters, letters[0])
    return {stem(form) for form in (plain, folded, normalise(transcribed)) if form}


def search_words(query: str) -> list[set[str]]:
    """What to look for: one set of alternatives per word of the query.

    An entry matches if it contains, for every word, any of the
    alternatives — in whatever order.
    """
    words = [word for word in _SEPARATORS.split(query) if word]
    return [spellings for word in words if (spellings := _spellings(word))]


def compact(value: str) -> str:
    """Normalised without spaces and hyphens, to compare compounds however
    they are written: `Kaffee-Mühle`, `Kaffee Mühle`, `Kaffeemühle`."""
    return _SEPARATORS.sub("", normalise(value))


def resembles(one: str, other: str) -> bool:
    """Whether either text contains the other, whatever the hyphens and
    endings. Compared as a whole and word by word: cutting `Kaffee-Mühle`
    word by word would no longer match the closed compound, while `Mühlen,
    elektrisch` only matches once the first word has lost its ending."""

    def forms(value: str) -> tuple[str, str]:
        words = _SEPARATORS.split(normalise(value))
        return stem(compact(value)), "".join(stem(word) for word in words)

    return any(a in b or b in a for a, b in zip(forms(one), forms(other), strict=True))
