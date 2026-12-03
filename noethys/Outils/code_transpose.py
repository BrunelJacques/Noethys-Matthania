#-------------------------------------------------------------------------
# Application :    Outil de transposiion d'encodage des modules en utf-8
# Permet de réencoder les fichiers du sous-répertoire du path désigné,
# Auteur:           Gemini
# Demandeur:       J Brunel 2026-12
#-------------------------------------------------------------------------


from pathlib import Path
import re

EXTENSIONS = {".py", ".txt", ".md", ".csv", ".json", ".ini", ".cfg"}
IGNORED_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".idea", ".vscode"}

CODING_LINE_RE = re.compile(r"^\s*#.*coding[:=]\s*[-\w.]+\s*", re.IGNORECASE)
# Description de CODING_LINE_RE
"""
    # Version simple non compilée, équivalent à  x = txt.startswith("Hello"): 
    x = bool(re.match(r"^hello", txt, re.IGNORECASE))
    # Parémétrage du pattern de match
    ^ : ancre le début de la ligne (ou de la chaîne).
    \s* : zéro ou plusieurs espaces/tabulations en début de ligne.
    # : le caractère dièse qui introduit un commentaire (en Python, shell, etc.).
    .* : n'importe quel caractère (sauf saut de ligne), zéro ou plusieurs fois — capture par exemple -*-  ou des espaces supplémentaires avant coding.
    coding : le mot littéral coding (insensible à la casse avec re.IGNORECASE).
    [:=] : soit deux-points :, soit signe égal = (deux syntaxes courantes pour déclarer un encodage).
    \s* : zéro ou plusieurs espaces après : ou =.
    [-\w.]+ : un ou plusieurs caractères parmi tiret -, caractères de mot ([a-zA-Z0-9_]) et point . — couvre des noms d'encodage comme utf-8, iso-8859-15, cp1252 ou latin_1.
    \s* : zéro ou plusieurs espaces en fin de ligne.
    $ : ancre la fin de la ligne (attention aux caractères de fin de ligne non visibles)
"""

def detect_and_decode(raw: bytes) -> tuple[str, str] | None:
    for enc in ("utf-8-sig", "utf-8", "iso-8859-15", "cp1252"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return None


def process_tree(root: Path, dry_run: bool = True, remove_coding_lines: bool = False) -> None:
    converted = 0
    nbAlready_utf8 = 0
    lstAlready: list[Path] = []
    unresolved: list[Path] = []

    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in EXTENSIONS:
            continue

        raw = path.read_bytes()
        decoded = detect_and_decode(raw)
        if decoded is None:
            unresolved.append(path)
            continue

        text, source_enc = decoded
        new_text = text

        if remove_coding_lines:
            lines = new_text.splitlines(keepends=True)
            filtered = [line for line in lines if not CODING_LINE_RE.match(line)]
            new_text = "".join(filtered)

        new_bytes = new_text.encode("utf-8")
        needs_write = (source_enc not in ("utf-8", "utf-8-sig")) or (new_bytes != raw)

        if needs_write:
            converted += 1
            print(f"[{'DRY-RUN' if dry_run else 'OK'}] {path} ({source_enc} -> utf-8)")
            if not dry_run:
                path.write_bytes(new_bytes)
        else:
            nbAlready_utf8 += 1
            lstAlready.append(path)

    if unresolved:
        print("Fichiers non décodés automatiquement (à vérifier manuellement) :")
        for p in unresolved:
            print(f" - {p}")

    if lstAlready:
        print("Fichiers déjà en utf-8  :")
        for p in lstAlready:
            print(f" - {p}")

    print(f"\nRésumé : {converted} à convertir/mettre à jour, {nbAlready_utf8} déjà en UTF-8.")

def testLineMatch():
    raw = ROOT_DIR.read_bytes()
    decoded = detect_and_decode(raw)

    text, source_enc = decoded
    new_text = text
    lines = new_text.splitlines(keepends=True)

    filtered = [line[:-2] for line in lines if CODING_LINE_RE.match(line)]

    return filtered


if __name__ == "__main__":
    # Permet de réencoder les fichiers du sous-répertoire du path désigné
    # 1. Lancer d'abord en dry_run=True pour inspecter les fichiers détectés
    # 2. Passer dry_run=False une fois validé (et après sauvegarde / commit Git)

    ROOT_DIR = Path(".\\testPanel.py") # pour tester un échantillon: par exemple "..\Utils"
    print("Trouvé lignes coding: ", testLineMatch())

    # Lanceur de la transposiion sur tous les fichiers
    #ROOT_DIR = Path("..") # pour tester un folder: par exemple "..\Utils"
    #process_tree(ROOT_DIR, dry_run=True, remove_coding_lines=True)