"""Lapisan morfologi untuk teks bebas memakai CAMeL Tools (MSA).

Pakai:  .venv/bin/python scripts/analisis_morfologi.py "ذهب الطالب المجتهد إلى المدرسة"
Keluaran per kata: harakat lengkap, jenis kata, kasus akhir, status (definit/indefinit/idhafah), lemma.
Catatan: kasus dari CAMeL kadang 'u' (belum ditentukan). Itu tugas lapisan nahwu, bukan morfologi.
"""
import sys
from camel_tools.disambig.mle import MLEDisambiguator
from camel_tools.tokenizers.word import simple_word_tokenize

KASUS = {"n": "marfu'", "a": "manshub", "g": "majrur", "u": "?", "na": "-"}
STATUS = {"d": "ma'rifah (al)", "i": "nakirah", "c": "mudhaf", "u": "?", "na": "-"}

teks = " ".join(sys.argv[1:]) or "ذهب الطالب المجتهد إلى المدرسة صباحا"
mle = MLEDisambiguator.pretrained()
print(f"{'kata':<10}{'harakat':<14}{'jenis':<10}{'kasus':<10}{'status':<16}lemma")
for d in mle.disambiguate(simple_word_tokenize(teks)):
    a = d.analyses[0].analysis
    print(f"{d.word:<10}{a['diac']:<14}{a['pos']:<10}{KASUS.get(a.get('cas','na'),'-'):<10}"
          f"{STATUS.get(a.get('stt','na'),'-'):<16}{a.get('lex','')}")
