"""Ubah Quranic Treebank (NoorBayan) jadi JSONL per kata, siap dipakai melatih/menguji tools i'rab.

Pakai:  python scripts/ekstrak_treebank_quran.py
Input : data/Quranic/corpus/extracted/Quranic.utf8.tsv
Output: data/olahan/quran_irab.jsonl  (satu baris = satu token)
        data/olahan/statistik_label.tsv
"""
import csv, json, re, collections, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "data/Quranic/corpus/extracted/Quranic.utf8.tsv"
OUT = ROOT / "data/olahan/quran_irab.jsonl"
STAT = ROOT / "data/olahan/statistik_label.tsv"

KASUS = {"NOM": "مرفوع", "ACC": "منصوب", "GEN": "مجرور"}
MOOD = {"IND": "مرفوع", "SUBJ": "منصوب", "JUS": "مجزوم"}

def normalisasi(label_ar: str) -> str:
    """Satukan varian seperti 'اسم يكون', 'اسم كانت' -> 'اسم كان وأخواتها'."""
    m = re.match(r"^(اسم|خبر) (\S+)$", label_ar)
    if not m:
        return label_ar
    jenis, amil = m.groups()
    if amil in {"إن", "أن", "ان", "كأن", "لكن", "ليت", "لعل"}:
        return f"{jenis} إنّ وأخواتها"
    if amil in {"كاد", "اكاد", "يكاد", "تكاد", "عسى"}:
        return f"{jenis} كاد وأخواتها"
    if amil == "لا":
        return f"{jenis} لا النافية للجنس"
    if amil == "ما":
        return f"{jenis} ما الحجازية"
    return f"{jenis} كان وأخواتها"

rows = list(csv.DictReader(open(SRC, encoding="utf-8"), delimiter="\t"))
by_id = {r["tid"]: r for r in rows}
stat = collections.Counter()
n = 0
with open(OUT, "w", encoding="utf-8") as f:
    for r in rows:
        if r["uthmani_token"] == "(*)":          # node tersembunyi (mahdzuf/muqaddar)
            continue
        label = r["rel_label_ar"]
        if label in ("NonRel", "_"):
            label = None
        label_norm = normalisasi(label) if label else None
        kasus = KASUS.get(r["nominal_case"]) or MOOD.get(r["verb_mood"]) or None
        rec = {
            "lokasi": r["location"].strip("()"),
            "surah": int(r["chapter_id"]), "ayat": int(r["verse_id"]),
            "kata_ke": int(r["word_id"]), "segmen_ke": int(r["tok_id"]),
            "teks": r["uthmani_token"],
            "imlai": r["imlaai_token"],
            "jenis_segmen": r["segment"],          # PREFIX / STEM / SUFFIX
            "pos": r["pos"], "pos_ar": r["pos_ar"],
            "lemma": r["lemma_ar"] if r["lemma_ar"] != "ـ" else None,
            "akar": r["root_ar"] if r["root_ar"] != "ـ" else None,
            "kasus": kasus,                        # marfu'/manshub/majrur/majzum
            "label_irab": label,                   # label asli treebank
            "label_irab_norm": label_norm,         # label disatukan per bab
            "induk_tid": r["ref_token_id"],
            "arti_en": r["trans"] if r["trans"] != "_" else None,
        }
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
        if label_norm:
            stat[label_norm] += 1
with open(STAT, "w", encoding="utf-8") as f:
    f.write("label_irab_norm\tjumlah\n")
    for k, v in stat.most_common():
        f.write(f"{k}\t{v}\n")
print(f"{n} token ditulis ke {OUT.relative_to(ROOT)}; {len(stat)} label berbeda")
