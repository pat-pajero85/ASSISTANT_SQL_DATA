"""Faux client Gemini pour tester sans réseau."""
import json
from types import SimpleNamespace


class FauxClient:
    def __init__(self, reponses):
        """reponses : liste de dict (renvoyés en JSON), de str (texte brut) ou d'exceptions."""
        self.reponses = list(reponses)
        self.prompts = []
        self.modeles = []
        self.configs = []
        self.models = SimpleNamespace(generate_content=self._generer)

    def _generer(self, model, contents, config=None):
        self.prompts.append(contents)
        self.modeles.append(model)
        self.configs.append(config)
        r = self.reponses.pop(0)
        if isinstance(r, Exception):
            raise r
        texte = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
        return SimpleNamespace(text=texte, usage_metadata=SimpleNamespace(
            prompt_token_count=100, candidates_token_count=20))


def ok(sql, explication="Explication."):
    return {"statut": "ok", "sql": sql, "explication": explication}
