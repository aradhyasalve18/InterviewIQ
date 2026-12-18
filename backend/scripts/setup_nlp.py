"""One-time NLP downloads: spaCy English model + NLTK corpora. Run:  python scripts/setup_nlp.py"""
import subprocess
import sys

subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"], check=False)
import nltk  # noqa: E402

for pkg in ("stopwords", "punkt_tab", "wordnet"):
    print(pkg, nltk.download(pkg, quiet=True))
print("NLP setup finished.")
