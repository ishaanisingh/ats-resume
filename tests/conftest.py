"""The scoring code imports spaCy and Sentence Transformers only for type hints
and model objects. These tests pass in fake models, so if the real libraries are
not installed, empty stand-ins are enough and CI stays fast."""
import importlib.util
import sys
import types

for name, attr in [("spacy", "Language"), ("sentence_transformers", "SentenceTransformer")]:
    if importlib.util.find_spec(name) is None:
        stub = types.ModuleType(name)
        setattr(stub, attr, object)
        sys.modules[name] = stub
