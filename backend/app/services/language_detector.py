import re
from collections import Counter

from app.schemas import DetectedMetadata, LanguageMismatch

# Deterministic, lightweight language signals. Patterns are intentionally specific to avoid
# incidental mentions (e.g. "C++ is faster" alone shouldn't count without code-like tokens).
LANG_PATTERNS: dict[str, list[str]] = {
    "python": [r"\bdef\s+\w+\s*\(", r"\bimport\s+\w+", r"\bfrom\s+\w+\s+import\b", r"\bprint\s*\(", r"\belif\b", r"self\.", r"\bNone\b"],
    "cpp": [r"#include\s*<", r"\bstd::\w+", r"\bcout\s*<<", r"\bcin\s*>>", r"\bint\s+main\s*\(", r"\busing\s+namespace\s+std\b"],
    "c": [r"#include\s*<stdio\.h>", r"\bprintf\s*\(", r"\bscanf\s*\(", r"\bint\s+main\s*\("],
    "java": [r"\bpublic\s+class\b", r"\bSystem\.out\.println", r"\bpublic\s+static\s+void\s+main", r"\bnew\s+\w+\s*\("],
    "javascript": [r"\bconsole\.log\s*\(", r"\bfunction\s+\w+\s*\(", r"\bconst\s+\w+\s*=", r"\blet\s+\w+\s*=", r"=>"],
    "typescript": [r"\binterface\s+\w+", r":\s*(string|number|boolean)\b", r"\btype\s+\w+\s*="],
    "sql": [r"\bSELECT\b.+\bFROM\b", r"\bINSERT\s+INTO\b", r"\bCREATE\s+TABLE\b", r"\bJOIN\b.+\bON\b", r"\bGROUP\s+BY\b"],
}

LANG_ALIASES = {
    "py": "python",
    "python": "python",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "c++": "cpp",
    "cpp": "cpp",
    "c": "c",
    "java": "java",
    "sql": "sql",
}


def normalize_language(value: str | None) -> str:
    if not value:
        return ""
    v = value.strip().lower()
    return LANG_ALIASES.get(v, v)


def detect_languages_from_text(text: str) -> list[str]:
    found: list[str] = []
    for lang, pats in LANG_PATTERNS.items():
        if any(re.search(p, text, re.IGNORECASE | re.MULTILINE) for p in pats):
            found.append(lang)
    return found


def _score_languages(text: str) -> list[tuple[str, int]]:
    scores: list[tuple[str, int]] = []
    for lang, pats in LANG_PATTERNS.items():
        score = sum(len(re.findall(p, text, re.IGNORECASE | re.MULTILINE)) for p in pats)
        # require at least 2 signal hits to count as "used" (reduces incidental mention false positives)
        if score >= 2:
            scores.append((lang, score))
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores


def detect_code_language(code: str) -> str | None:
    scores = _score_languages(code)
    return scores[0][0] if scores else None


def detect_pdf_languages(text: str) -> list[str]:
    return [lang for lang, _ in _score_languages(text)]


SUBJECT_TOPIC_RULES: list[tuple[str, list[str], list[str]]] = [
    # (subject, topic_keywords -> topic label candidates inferred from text, subject keywords)
    ("Data Structures & Algorithms", ["binary search", "loop invariant", "linked list", "stack", "queue", "tree", "graph", "sorting", "hash table", "recursion", "big o", "time complexity"], ["data structure", "algorithm", "dsa"]),
    ("Database Management Systems", ["sql", "join", "normalization", "transaction", "index", "relational", "select", "primary key", "foreign key"], ["database", "dbms", "rdbms"]),
    ("Web Development", ["react", "hook", "component", "dom", "css", "html", "javascript", "frontend", "usestate", "useeffect"], ["web development", "frontend", "react"]),
    ("Operating Systems", ["process", "thread", "scheduling", "deadlock", "memory management", "paging", "semaphore"], ["operating system", "os"]),
    ("Object-Oriented Programming", ["class", "inheritance", "polymorphism", "encapsulation", "abstraction", "interface"], ["object oriented", "oop"]),
]

TOPIC_PATTERNS = [
    r"\b(binary search)\b",
    r"\b(linked list(?:s)?)\b",
    r"\b(stack(?:s)?)\b",
    r"\b(queue(?:s)?)\b",
    r"\b(hash table(?:s)?|hash map(?:s)?)\b",
    r"\b(sql\s+join(?:s)?|inner join|left join|right join)\b",
    r"\b(react\s+hooks?|useState|useEffect)\b",
    r"\b(loop invariant(?:s)?)\b",
    r"\b(recursion)\b",
    r"\b(sorting|merge sort|quick sort|bubble sort)\b",
]


def _extract_title_candidate(text: str) -> str | None:
    # Look at first meaningful lines for a title-like heading.
    for raw in text.splitlines()[:25]:
        line = re.sub(r"\s+", " ", raw).strip(" -:\t")
        if not line or len(line) < 4 or len(line) > 90:
            continue
        if re.match(r"^(page\s*\d+|\d+)$", line.lower()):
            continue
        # Avoid code-like lines
        if sum(ch in line for ch in "{}();=<>[]") >= 3:
            continue
        # Prefer lines that look like headings/titles
        if re.search(r"\b(lecture|notes?|assignment|lab|chapter|topic|introduction to|tutorial)\b", line.lower()) or line.istitle() or line.isupper() or len(line.split()) <= 8:
            cleaned = re.sub(r"^(lecture\s*notes?\s*[:\-]?\s*|chapter\s*\d+\s*[:\-]?\s*)", "", line, flags=re.IGNORECASE).strip()
            if cleaned:
                return cleaned[:120]
    return None


def detect_document_metadata(text: str) -> DetectedMetadata:
    if not text or len(text.strip()) < 40:
        return DetectedMetadata(confidence="low", notes=["Insufficient extracted text to identify metadata."])

    lower = text.lower()
    lang_scores = _score_languages(text)
    languages = [lang for lang, _ in lang_scores]

    # Subject scoring
    subject_scores: Counter[str] = Counter()
    for subject, topic_keywords, subject_keywords in SUBJECT_TOPIC_RULES:
        for kw in subject_keywords:
            if kw in lower:
                subject_scores[subject] += 3
        for kw in topic_keywords:
            if kw in lower:
                subject_scores[subject] += 1

    subject = subject_scores.most_common(1)[0][0] if subject_scores else None

    # Topic detection
    topic_hits: list[str] = []
    for pat in TOPIC_PATTERNS:
        m = re.search(pat, lower)
        if m:
            topic_hits.append(re.sub(r"\s+", " ", m.group(1)).strip().title())
    # de-dupe preserve order
    seen = set()
    topics: list[str] = []
    for t in topic_hits:
        k = t.lower()
        if k not in seen:
            seen.add(k)
            topics.append(t)

    title = _extract_title_candidate(text)
    assignment = topics[0] if topics else title

    # Concepts: combine topic hits + a few meaningful keywords
    concept_candidates = topics[:]
    for _, topic_keywords, _ in SUBJECT_TOPIC_RULES:
        for kw in topic_keywords:
            if kw in lower and kw.title() not in concept_candidates and len(concept_candidates) < 8:
                # avoid overly generic SQL token as concept when we already have SQL Join etc.
                if kw == "sql" and any("sql" in c.lower() for c in concept_candidates):
                    continue
                concept_candidates.append(kw.title())
    concepts = concept_candidates[:8]

    # Confidence
    signals = 0
    if subject:
        signals += 1
    if assignment:
        signals += 1
    if languages:
        signals += 1
    if len(text.strip()) > 300:
        signals += 1
    confidence = "high" if signals >= 3 else "medium" if signals == 2 else "low"

    notes: list[str] = []
    if not subject:
        notes.append("Could not confidently identify subject; please confirm.")
    if not assignment:
        notes.append("Could not confidently identify assignment/topic; please confirm.")
    if not languages:
        notes.append("No clear programming language detected from the document text.")
    if len(languages) > 1:
        notes.append("Multiple programming languages detected; this may be a mixed-language document.")

    return DetectedMetadata(
        subject=subject,
        assignment=assignment,
        programming_languages=languages,
        concepts=concepts,
        confidence=confidence,
        notes=notes,
    )


def evaluate_language_mismatch(
    selected_language: str | None,
    pdf_languages: list[str] | None,
    code_language: str | None = None,
) -> LanguageMismatch:
    selected = normalize_language(selected_language)
    pdf_langs = [normalize_language(x) for x in (pdf_languages or []) if normalize_language(x)]
    code_lang = normalize_language(code_language) or None

    # de-dupe pdf langs
    seen = set()
    pdf_langs_unique: list[str] = []
    for l in pdf_langs:
        if l not in seen:
            seen.add(l)
            pdf_langs_unique.append(l)

    mismatch = False
    severity = "none"
    parts: list[str] = []

    if selected and pdf_langs_unique and selected not in pdf_langs_unique:
        # If PDF is clearly single-language and different, it's a meaningful mismatch.
        if len(pdf_langs_unique) == 1:
            mismatch = True
            severity = "warning"
            parts.append(
                f"Selected language is {selected}, but the uploaded material appears to contain {pdf_langs_unique[0]} examples."
            )
        else:
            # mixed-language doc: warn softly (selected not among detected)
            mismatch = True
            severity = "info"
            parts.append(
                f"Selected language is {selected}. The uploaded material appears to include multiple languages ({', '.join(pdf_langs_unique)})."
            )

    if code_lang and selected and code_lang != selected:
        mismatch = True
        severity = "warning"
        parts.append(f"Submitted code appears to be {code_lang}, which differs from the selected language ({selected}).")

    if code_lang and pdf_langs_unique and code_lang not in pdf_langs_unique:
        # code differs from PDF (may be okay) - inform only if not already a stronger warning
        if not parts:
            severity = "info"
        parts.append(
            f"Submitted code appears to be {code_lang} while the document shows {', '.join(pdf_langs_unique)}."
        )
        mismatch = mismatch or (severity != "none")

    message = " ".join(parts).strip()
    if not message:
        message = "No language mismatch detected."

    return LanguageMismatch(
        selected_language=selected or (selected_language or ""),
        pdf_languages=pdf_langs_unique,
        code_language=code_lang,
        is_mismatch=mismatch,
        severity=severity,
        message=message,
    )