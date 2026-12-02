"""Corrects the misreadings of the scanner's text recogniser ('paynent' for payment, 'offcer' for officer, 'govemment' for government, 'shali' for shall).

The words of the documents that have a text layer (about ten million characters of Acts and Rules) are the vocabulary: scripts/data/act-library/ocr-vocab.txt (word<TAB>count), made by
`python scripts/ocr_fix.py --make-vocab` from the library files that were not read by OCR. A word of an OCR page that is not in the vocabulary (or is there only once or twice) and
that is one edit away from exactly one frequent word of the vocabulary is replaced by that word; when two frequent words are as likely the word is left alone. Names are safe: a word
that the document itself uses several times is never changed. Every change is counted and the first ones are kept (qa["ocr_fixes"]) so they can be checked.
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VOCAB_FILE = HERE / "data" / "act-library" / "ocr-vocab.txt"
WORD = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{4,18}(?![A-Za-z0-9])")
LETTERS = "abcdefghijklmnopqrstuvwxyz"
NUMBER_COMMA = re.compile(r"(?m)^([ ]*)(\d{1,3}[A-Z]?)[,;][ ]+(?=[A-Z][a-z])")      # "4, Secondary standards" for "4. Secondary standards"
_VOCAB = None


def load_vocab():
    global _VOCAB
    if _VOCAB is None:
        _VOCAB = {}
        if VOCAB_FILE.exists():
            for line in VOCAB_FILE.read_text(encoding="utf-8").splitlines():
                w, _, c = line.partition("\t")
                if w and c.isdigit():
                    _VOCAB[w] = int(c)
    return _VOCAB


CONFUSIONS = (("rn", "m"), ("m", "rn"), ("li", "h"), ("h", "li"), ("cl", "d"), ("vv", "w"), ("ii", "n"), ("fi", "ffi"), ("f", "ff"), ("fl", "ffl"), ("ni", "m"), ("in", "m"),
              ("ln", "h"), ("c", "e"), ("e", "c"), ("rn", "ru"), ("u", "n"), ("n", "u"), ("l", "i"), ("i", "l"))


def confusions(word):
    """What a scanner mixes up (m and rn, h and li, c and e ...): the words one such mix-up away."""
    out = set()
    for src, dst in CONFUSIONS:
        start = 0
        while True:
            i = word.find(src, start)
            if i < 0:
                break
            out.add(word[:i] + dst + word[i + len(src):])
            start = i + 1
    out.discard(word)
    return out


def edits1(word):
    """The words one edit away: a letter dropped by the scanner (insert), a wrong letter (substitute), a stray letter (delete: only from a word of six letters or more), plus the usual mix-ups.
    A word of four letters is only tried with the mix-ups (inay -> may); shorter ones are left alone."""
    out = confusions(word)
    if len(word) >= 5:
        splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
        if len(word) >= 6:
            out |= {a + b[1:] for a, b in splits if b}
        out |= {a + c + b[1:] for a, b in splits if b for c in LETTERS}
        out |= {a + c + b for a, b in splits for c in LETTERS}
    out.discard(word)
    return out


def case_like(model, word):
    if model.isupper():
        return word.upper()
    if model[:1].isupper():
        return word.capitalize()
    return word


_SPELL = None


def speller():
    """pyspellchecker (MIT; a dictionary of general English with word frequencies) when it can be imported: a word that is in it is a real word and is never changed."""
    global _SPELL
    if _SPELL is None:
        try:
            from spellchecker import SpellChecker
            _SPELL = SpellChecker()
        except Exception:  # noqa: BLE001
            _SPELL = False
    return _SPELL or None


def fix_pages(texts, own_counts=None, sample=None):
    """texts: page texts read by OCR -> (fixed page texts, number of words changed). `sample` (a list) receives the first changes as 'wrong -> right (times)'."""
    vocab = load_vocab()
    spell = speller()
    if not vocab or spell is None:
        return texts, 0       # without the dictionary a real word cannot be told from a misreading: nothing is changed
    if own_counts is None:
        own_counts = collections.Counter(w.lower() for t in texts for w in WORD.findall(t))
    changes = collections.Counter()

    def weight(c):
        return vocab.get(c, 0) + 1000.0 * (spell.word_usage_frequency(c) if c in spell else 0.0)

    def repair(match):
        word = match.group(0)
        low = word.lower()
        if low in vocab or low in spell or own_counts.get(low, 0) >= 3:
            return word          # a real word, or a name the document uses again and again
        cands = [(weight(c), c) for c in edits1(low) if vocab.get(c, 0) >= 8 or (c in spell and spell.word_usage_frequency(c) > 2e-6)]
        if not cands:
            return word
        cands.sort(reverse=True)
        best = cands[0]
        if len(cands) > 1 and cands[1][0] * 3 > best[0]:
            return word          # two words are as likely: not decided here
        changes[(low, best[1])] += 1
        return case_like(word, best[1])

    fixed = [NUMBER_COMMA.sub(lambda m: m.group(1) + m.group(2) + ". ", WORD.sub(repair, t)) for t in texts]
    if sample is not None:
        sample.extend(f"{a} -> {b} ({n})" for (a, b), n in changes.most_common(40))
    return fixed, sum(changes.values())


def make_vocab(folder):
    counts = collections.Counter()
    for f in sorted(Path(folder).glob("*.json.gz")):
        data = json.loads(gzip.decompress(f.read_bytes()))
        notes = " ".join(str(x) for x in (data.get("qa", {}).get("notes") or []))
        if "OCR" in notes or data.get("book") and "OCR" in notes:
            continue

        def walk(nodes):
            for n in nodes:
                yield n
                yield from walk(n.get("children") or [])

        for n in walk(data.get("nodes", [])):
            text = re.sub(r"<[^>]+>", " ", n.get("body_html") or "") + " " + (n.get("title") or "")
            counts.update(w.lower() for w in WORD.findall(text))
    keep = [(w, c) for w, c in counts.items() if c >= 3]
    VOCAB_FILE.write_text("\n".join(f"{w}\t{c}" for w, c in sorted(keep)) + "\n", encoding="utf-8")
    print(f"{len(keep)} words in {VOCAB_FILE.name} (from {sum(counts.values()):,} words)")


if __name__ == "__main__":
    if "--make-vocab" in sys.argv:
        make_vocab(sys.argv[sys.argv.index("--make-vocab") + 1] if len(sys.argv) > sys.argv.index("--make-vocab") + 1 and not sys.argv[sys.argv.index("--make-vocab") + 1].startswith("--") else HERE / "data" / "act-library")
    else:
        sys.exit(__doc__)
