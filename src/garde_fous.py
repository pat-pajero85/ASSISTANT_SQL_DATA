"""Contrôle du SQL généré avant exécution : lecture seule, une instruction, tables connues."""
import re

from src import config

INTERDITS = ("INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE",
             "ATTACH", "DETACH", "PRAGMA", "VACUUM", "REINDEX", "TRUNCATE", "GRANT")


class RequeteRefusee(Exception):
    pass


def _sans_commentaires(sql: str) -> str:
    """Retire -- … et /* … */ hors des chaînes entre apostrophes."""
    sortie, i, n, dans_chaine = [], 0, len(sql), False
    while i < n:
        c = sql[i]
        if dans_chaine:
            sortie.append(c)
            if c == "'":
                dans_chaine = False
            i += 1
        elif c == "'":
            dans_chaine = True
            sortie.append(c)
            i += 1
        elif sql.startswith("--", i):
            fin = sql.find("\n", i)
            i = n if fin == -1 else fin
        elif sql.startswith("/*", i):
            fin = sql.find("*/", i + 2)
            i = n if fin == -1 else fin + 2
        else:
            sortie.append(c)
            i += 1
    return "".join(sortie)


def _masquer_chaines(sql: str) -> str:
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def valider_sql(sql: str, tables_autorisees: set[str]) -> str:
    propre = _sans_commentaires(sql or "").strip()
    masque = _masquer_chaines(propre)
    morceaux = [m for m in masque.split(";") if m.strip()]
    if not morceaux:
        raise RequeteRefusee("Requête vide.")
    if len(morceaux) > 1:
        raise RequeteRefusee("Une seule instruction SQL est autorisée.")
    if not re.match(r"^\s*(SELECT|WITH)\b", masque, re.I):
        raise RequeteRefusee("Seules les requêtes de lecture (SELECT) sont autorisées.")
    for mot in INTERDITS:
        if re.search(rf"\b{mot}\b", masque, re.I):
            raise RequeteRefusee(f"Instruction interdite : {mot}.")
    if re.search(r"\bsqlite_\w+", masque, re.I):
        raise RequeteRefusee("Les tables système ne sont pas accessibles.")
    ctes = {m.lower() for m in re.findall(r"(?:\bWITH|,)\s*(\w+)\s+AS\s*\(", masque, re.I)}
    autorisees = {t.lower() for t in tables_autorisees} | ctes
    for table in re.findall(r"\b(?:FROM|JOIN)\s+([A-Za-z_]\w*)", masque, re.I):
        if table.lower() not in autorisees:
            raise RequeteRefusee(f"Table inconnue : {table}.")
    propre = propre.rstrip().rstrip(";").rstrip()
    if not re.search(r"\bLIMIT\s+\d+", _masquer_chaines(propre), re.I):
        propre = f"{propre}\nLIMIT {config.LIMITE_LIGNES}"
    return propre
