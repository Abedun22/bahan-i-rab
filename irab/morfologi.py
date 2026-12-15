"""Lapis morfologi: memilih analisis CAMeL yang cocok dengan ejaan, harakat input, dan konteks."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

from camel_tools.disambig.mle import MLEDisambiguator
from camel_tools.morphology.analyzer import Analyzer
from camel_tools.morphology.database import MorphologyDB
from camel_tools.utils.dediac import dediac_ar

HARAKAT = "ًٌٍَُِّْٰ"
TATWEEL = "ـ"
ALIF_VARIAN = set("اأإآٱ")


@lru_cache(maxsize=1)
def _mesin():
    db = MorphologyDB.builtin_db()
    return Analyzer(db), MLEDisambiguator.pretrained()


def bersihkan(teks: str) -> str:
    return teks.replace(TATWEEL, "").replace("ٱ", "ا")


def huruf_dan_harakat(kata: str) -> list[tuple[str, str]]:
    """Pecah kata jadi pasangan (huruf, harakat-harakat sesudahnya)."""
    hasil: list[list[str]] = []
    for ch in kata:
        if ch in HARAKAT:
            if hasil:
                hasil[-1][1] += ch
        else:
            hasil.append([ch, ""])
    return [(h, d) for h, d in hasil]


def ejaan_cocok(input_gundul: str, kandidat_gundul: str) -> bool:
    """Hamzah harus sama persis, kecuali input menulis alif polos (ا) atau ya/alif maqshurah bertukar."""
    if len(input_gundul) != len(kandidat_gundul):
        return False
    for a, b in zip(input_gundul, kandidat_gundul):
        if a == b:
            continue
        if a == "ا" and b in ALIF_VARIAN:
            continue
        if {a, b} <= {"ى", "ي"} and a == "ي":
            continue
        if {a, b} == {"ه", "ة"} and a == "ه":
            continue
        return False
    return True


def harakat_cocok(input_kata: str, kandidat_diac: str) -> int | None:
    """Kembalikan jumlah harakat yang cocok; None jika ada yang bertentangan."""
    a = huruf_dan_harakat(input_kata)
    b = huruf_dan_harakat(kandidat_diac)
    if len(a) != len(b):
        return 0 if not any(d for _, d in a) else None
    skor = 0
    for (_, da), (_, db) in zip(a, b):
        if not da:
            continue
        # tanwin vs harakat tunggal dianggap berbeda; syaddah boleh hilang di kandidat
        da_inti = da.replace("ّ", "")
        db_inti = db.replace("ّ", "")
        if not db_inti:
            continue
        if da_inti and da_inti != db_inti:
            return None
        skor += 1
    return skor


@dataclass
class Kata:
    asli: str                      # teks seperti yang ditulis pengguna
    gundul: str                    # tanpa harakat
    kandidat: list[dict]           # analisis yang lolos, urut dari paling mungkin
    dipilih: dict | None = None
    berharakat_input: bool = False
    catatan: list[str] = field(default_factory=list)

    @property
    def a(self) -> dict:
        return self.dipilih or {}

    def pilih(self, syarat) -> bool:
        """Pilih kandidat pertama yang memenuhi syarat; True jika ada."""
        for k in self.kandidat:
            if syarat(k):
                self.dipilih = k
                return True
        return False

    def ada(self, syarat) -> bool:
        return any(syarat(k) for k in self.kandidat)


def analisis_kalimat(teks: str) -> list[Kata]:
    analyzer, mle = _mesin()
    token = [t for t in re.findall(r"[ء-يٰٱً-ْـ]+", teks)]
    hasil: list[Kata] = []
    gundul_semua = [dediac_ar(bersihkan(t)) for t in token]
    urutan_mle = mle.disambiguate(gundul_semua)
    for t, g, d in zip(token, gundul_semua, urutan_mle):
        t = bersihkan(t)
        berharakat = any(c in HARAKAT for c in t)
        semua = analyzer.analyze(g)
        # urutkan: peringkat MLE dulu, sisanya menyusul
        peringkat = {id(x.analysis): i for i, x in enumerate(d.analyses)}
        kunci_mle = [x.analysis for x in d.analyses]
        gabung = kunci_mle + [a for a in semua if all(a is not b for b in kunci_mle)]
        lolos = []
        for a in gabung:
            kg = dediac_ar(bersihkan(a.get("diac", "")))
            if not ejaan_cocok(g, kg):
                continue
            skor = harakat_cocok(t, bersihkan(a["diac"])) if berharakat else 0
            if skor is None:
                continue
            lolos.append((-(skor or 0), len(lolos), a))
        lolos.sort(key=lambda x: (x[0], x[1]))
        kandidat = [a for _, _, a in lolos]
        if not kandidat:  # tidak dikenal: buat analisis kosong
            kandidat = [{"diac": t, "lex": g, "pos": "noun", "cas": "u", "stt": "u", "num": "s",
                         "gen": "m", "bw": f"{t}/NOUN", "enc0": "0", "prc0": "0", "prc1": "0",
                         "prc2": "0", "prc3": "0", "asp": "na", "mod": "na", "vox": "na",
                         "per": "na", "form_num": "s", "rat": "na", "tidak_dikenal": True}]
        if len(kandidat) == 1 and kandidat[0].get("pos") == "noun_prop" and kandidat[0].get("diac") == g:
            tebakan = tebak_oov(g)
            if tebakan:
                kandidat = [tebakan] + kandidat
        hasil.append(Kata(asli=t, gundul=g, kandidat=kandidat, dipilih=kandidat[0],
                          berharakat_input=berharakat))
    return hasil


def segmen(a: dict) -> tuple[list[tuple[str, str]], list[tuple[str, str]], tuple[str, str] | None]:
    """Pisahkan bw menjadi (proklitik, inti, enklitik). Tiap elemen = (teks, TAG)."""
    bagian = []
    for s in a.get("bw", "").split("+"):
        if "/" in s:
            teks, tag = s.rsplit("/", 1)
            bagian.append((teks, tag))
    n_pro = sum(1 for k in ("prc3", "prc2", "prc1") if a.get(k) not in (None, "0", "na"))
    pro = bagian[:n_pro]
    sisa = bagian[n_pro:]
    enk = None
    if a.get("enc0") not in (None, "0", "na") and len(sisa) > 1:
        enk = sisa[-1]
        sisa = sisa[:-1]
    return pro, sisa, enk


def lemma_gundul(a: dict) -> str:
    return dediac_ar(a.get("lex", "")).replace("ٱ", "ا")


def tebak_oov(g: str) -> dict | None:
    """Kata yang tidak ada di kamus CAMeL: tebak dari akhiran jamak/mutsanna (misalnya مسرعين)."""
    dasar = {"pos": "adj" if g.startswith(("م", "ال")) else "noun", "stt": "i", "gen": "m",
             "enc0": "0", "prc0": "0", "prc1": "0", "prc2": "0", "prc3": "0", "asp": "na", "mod": "na",
             "vox": "na", "per": "na", "rat": "na", "tebakan": True}
    if g.startswith("ال"):
        dasar["prc0"], dasar["stt"] = "Al_det", "d"
    akhiran = [("ين", "MASC_PL", "p", "m", "ag"), ("ون", "MASC_PL", "p", "m", "n"),
               ("ات", "FEM_PL", "p", "f", "u"), ("ان", "MASC_DU", "d", "m", "n")]
    for akh, tag, num, gen, cas in akhiran:
        if g.endswith(akh) and len(g) >= 5:
            inti = g[: -len(akh)]
            d = dict(dasar, diac=g, lex=inti, num=num, form_num=num, gen=gen, cas=cas[0] if cas != "u" else "u",
                     bw=f"{inti}/{dasar['pos'].upper()}+{akh}/NSUFF_{tag}")
            return d
    return None
