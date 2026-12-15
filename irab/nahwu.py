"""Lapis nahwu: menentukan kedudukan (mahal) setiap kata dengan aturan tingkat Al-Ajurumiyah.

Cara kerja: kata dibaca dari kanan ke kiri (urutan teks), sambil menyimpan "harapan" dari
'amil sebelumnya: huruf jar menunggu majrur, إنّ menunggu isim lalu khabar, fi'il menunggu fa'il
lalu maf'ul bih, mubtada' menunggu khabar, dan seterusnya.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import leksikon as L
from .alamat import fail_bariz, jenis_isim
from .morfologi import Kata, lemma_gundul, segmen

PERAN = {
    # kunci: (Arab, Indonesia)
    "fail": ("فاعل", "fa'il"),
    "naibul_fail": ("نائب فاعل", "naibul fa'il"),
    "maful_bih": ("مفعول به", "maf'ul bih"),
    "maful_muthlaq": ("مفعول مطلق", "maf'ul muthlaq"),
    "zharaf": ("ظرف", "zharaf"),
    "hal": ("حال", "hal"),
    "mubtada": ("مبتدأ", "mubtada'"),
    "mubtada_muakhkhar": ("مبتدأ مؤخر", "mubtada' muakhkhar"),
    "khabar": ("خبر", "khabar"),
    "isim_inna": ("اسم {amil}", "isim {amil}"),
    "khabar_inna": ("خبر {amil}", "khabar {amil}"),
    "isim_kana": ("اسم {amil}", "isim {amil}"),
    "khabar_kana": ("خبر {amil}", "khabar {amil}"),
    "majrur": ("اسم مجرور", "isim majrur"),
    "mudhaf_ilaih": ("مضاف إليه", "mudhaf ilaih"),
    "naat": ("نعت", "na'at"),
    "badal": ("بدل", "badal"),
    "mathuf": ("معطوف", "ma'thuf"),
    "munada": ("منادى", "munada"),
    "tidak_jelas": ("لم يُحدَّد", "belum bisa ditentukan"),
}
KASUS_PERAN = {
    "fail": "raf", "naibul_fail": "raf", "mubtada": "raf", "mubtada_muakhkhar": "raf", "khabar": "raf",
    "isim_kana": "raf", "khabar_inna": "raf", "maful_bih": "nashb", "maful_muthlaq": "nashb",
    "zharaf": "nashb", "hal": "nashb", "isim_inna": "nashb", "khabar_kana": "nashb",
    "majrur": "jarr", "mudhaf_ilaih": "jarr",
}


@dataclass
class Unit:
    teks: str
    kelas: str                  # huruf / fiil / isim / dhamir
    kata: Kata | None = None
    a: dict = field(default_factory=dict)
    peran: str | None = None
    kasus: str | None = None    # raf / nashb / jarr / jazm
    mabni: bool = False
    amil: str | None = None     # nama 'amil, misalnya في، إنّ، لن
    fungsi: tuple[str, str] | None = None  # untuk huruf: (Arab, Indonesia)
    tambahan: list[tuple[str, str]] = field(default_factory=list)  # kalimat i'rab tambahan
    mudhaf: bool = False
    jenis_mabni: str | None = None  # dhamir / isyarah / maushul / istifham
    nama_dhamir: str | None = None
    bina: str | None = None         # harakat bina' untuk dhamir/huruf
    inti_gundul: str = ""
    kata_ke: int = 0
    rujukan: "Unit | None" = None   # untuk na'at/ma'thuf/badal: yang diikuti
    nama_saja: bool = False


def _ma_rifah(u: Unit) -> bool:
    a = u.a
    return (a.get("prc0") == "Al_det" or a.get("pos") == "noun_prop" or u.mudhaf
            or u.jenis_mabni in ("dhamir", "isyarah", "maushul")
            or a.get("enc0") not in ("0", "na", None))


def _ma_rifah_kata(a: dict) -> bool:
    return a.get("prc0") == "Al_det" or a.get("pos") == "noun_prop" or a.get("enc0") not in ("0", "na", None)


def _isim(a: dict) -> bool:
    return a.get("pos", "").startswith(("noun", "adj", "pron", "abbrev")) or a.get("pos") in ("digit",)


def _fiil(a: dict) -> bool:
    return a.get("pos") == "verb"


class Pengurai:
    def __init__(self, kata: list[Kata]):
        self.kata = kata
        self.unit: list[Unit] = []
        self.reset_klausa()
        self.tunggu_jar: Unit | None = None
        self.tunggu_mood: tuple[str, str] | None = None   # (kasus, nama 'amil)
        self.tunggu_athaf: Unit | None = None
        self.tunggu_munada = False

    # ---------- keadaan klausa ----------
    def reset_klausa(self):
        self.fiil: Unit | None = None
        self.fail_terisi = False
        self.fail_wajib_mustatir = False
        self.jumlah_maful = 0
        self.mubtada: Unit | None = None
        self.khabar_terisi = False
        self.nawasikh: tuple[str, Unit] | None = None  # ('inna'|'kana', unit)
        self.nawasikh_isim = False
        self.nawasikh_khabar = False
        self.awal_jar: Unit | None = None  # klausa diawali jar-majrur (calon khabar muqaddam)
        self.shilah = False
        self.fiil_shilah = False
        self.inna_khabar_muqaddam = False

    # ---------- utilitas ----------
    def tambah(self, u: Unit) -> Unit:
        self.unit.append(u)
        return u

    def isim_terakhir(self, kecuali=("mudhaf_ilaih", "naat", "badal")) -> Unit | None:
        for u in reversed(self.unit):
            if u.kelas in ("isim", "dhamir") and u.peran and u.peran not in kecuali:
                return u
        return None

    def pilih_kandidat(self, i: int, k: Kata):
        """Sesuaikan pilihan analisis dengan konteks sebelum dibaca."""
        g = k.gundul
        berikut = self.kata[i + 1] if i + 1 < len(self.kata) else None
        sebelum = self.unit[-1] if self.unit else None

        if self.tunggu_jar is not None and not k.berharakat_input:
            if k.pilih(lambda a: _isim(a) and a.get("prc1") in ("0", "na") and a.get("cas") in ("g", "u")):
                return
        if self.tunggu_mood:
            if k.pilih(lambda a: _fiil(a) and a.get("asp") == "i" and a.get("vox") == "a" and a.get("prc1") in ("0", "na")):
                return
            if k.pilih(lambda a: _fiil(a) and a.get("asp") == "i" and a.get("prc1") in ("0", "na")):
                return
        if g in L.INNA and berikut is not None:
            berikut_fiil = berikut.kandidat and _fiil(berikut.kandidat[0]) and berikut.gundul not in L.HURUF_JAR
            if g == "أن" and berikut_fiil:
                if k.pilih(lambda a: a.get("pos") == "conj_sub" and "أَن" == a.get("diac")):
                    return
            if k.pilih(lambda a: a.get("pos") in ("verb_pseudo", "conj_sub", "conj") and "ّ" in a.get("diac", "")):
                return
        # setelah إنّ/أنّ dan huruf jar: utamakan isim
        if (sebelum is not None and sebelum.amil in L.INNA.values() and sebelum.kelas == "huruf"
                and g not in L.HURUF_JAR):
            if k.pilih(lambda a: _isim(a) and a.get("prc2") in ("0", "na") and a.get("prc1") in ("0", "na")):
                return
        # di posisi khabar, kata umum yang dianggap nama orang (نور) dibaca isim biasa
        menunggu_khabar = ((self.mubtada is not None and not self.khabar_terisi)
                           or (self.nawasikh is not None and self.nawasikh_isim and not self.nawasikh_khabar))
        if menunggu_khabar and k.a.get("pos") == "noun_prop" and not k.berharakat_input:
            k.pilih(lambda a: a.get("pos") in ("noun", "adj") and a.get("prc2") in ("0", "na"))
        isim_polos = lambda a: (_isim(a) and a.get("prc2") in ("0", "na") and a.get("pos") != "abbrev")
        # setelah fi'il (atau fa'il-nya), kata tanpa huruf 'athaf lebih mungkin isim daripada fi'il kedua
        if (sebelum is not None and self.fiil is not None and sebelum.kata_ke == i - 1 and not self.shilah
                and sebelum.kelas in ("fiil", "dhamir", "isim") and _fiil(k.a)):
            if k.pilih(isim_polos):
                return
        # mubtada' masih menunggu khabar: kata yang bisa dibaca isim dibaca isim
        if self.mubtada is not None and not self.khabar_terisi and _fiil(k.a) and self.fiil is None:
            if k.ada(lambda a: a.get("pos") == "adj") and k.pilih(lambda a: a.get("pos") == "adj"):
                return
            if k.a.get("pos") == "verb" and k.ada(lambda a: a.get("pos") == "noun" and a.get("prc0") != "Al_det"):
                if not k.ada(lambda a: _fiil(a) and a.get("asp") == "i"):
                    k.pilih(lambda a: a.get("pos") == "noun")
                    return
        # isim sesudah isim: kalau bisa dibaca sifat dan cocok ma'rifah/nakirahnya, baca sebagai sifat
        if sebelum is not None and sebelum.kelas == "isim" and sebelum.kata_ke == i - 1 and not sebelum.mabni:
            def sifat_cocok(a):
                return a.get("pos") == "adj" and a.get("prc2") in ("0", "na") and _ma_rifah_kata(a) == _ma_rifah(sebelum)
            if k.ada(sifat_cocok) and not (sebelum.peran == "mubtada" and not _ma_rifah_kata(k.a)):
                k.pilih(sifat_cocok)
                return

        # kata di awal kalimat yang bisa berupa fi'il amr (اكتب) dibaca amr jika ditulis tanpa hamzah
        if i == 0 and g.startswith("ا") and k.ada(lambda a: a.get("asp") == "c"):
            k.pilih(lambda a: a.get("asp") == "c")
        berikut_gundul = berikut.gundul if berikut is not None else ""
        awal_klausa = (not self.unit) or (sebelum is not None and sebelum.kelas == "huruf"
                                          and sebelum.fungsi and sebelum.fungsi[1] in ("huruf 'athaf", "huruf isti'naf"))
        if not k.berharakat_input and _fiil(k.a) or k.ada(_fiil):
            # (1) teks gundul: utamakan fi'il aktif (مبني للمعلوم)
            if not k.berharakat_input and _fiil(k.a) and k.a.get("vox") == "p":
                k.pilih(lambda a: _fiil(a) and a.get("vox") == "a" and a.get("asp") == k.a.get("asp")
                        and a.get("per") == k.a.get("per"))
            # (2) "نا" pada fi'il madhi gundul dibaca fa'il, bukan maf'ul
            if not k.berharakat_input and _fiil(k.a) and k.a.get("enc0") == "1p_dobj":
                k.pilih(lambda a: _fiil(a) and "PVSUFF_SUBJ:1P" in a.get("bw", "") and a.get("vox") == "a")
            # (3) awal klausa, diikuti isim ma'rifah: kata yang bisa fi'il madhi dibaca fi'il
            if (awal_klausa and not k.berharakat_input and not _fiil(k.a) and k.ada(
                    lambda a: _fiil(a) and a.get("asp") == "p" and a.get("vox") == "a")
                    and (berikut_gundul.startswith("ال") or (berikut is not None and berikut.a.get("pos") == "noun_prop"))
                    and g not in L.DHAMIR_MUNFASHIL | L.ISIM_ISYARAH):
                k.pilih(lambda a: _fiil(a) and a.get("asp") == "p" and a.get("vox") == "a")
        # nama orang yang diikuti lafzh الجلالة atau isim ma'rifah sesudah يا dibaca isim biasa (mudhaf)
        if k.a.get("pos") == "noun_prop" and (berikut_gundul in ("الله", "اللّٰه") or
                                              (self.tunggu_munada and berikut_gundul.startswith("ال"))):
            k.pilih(lambda a: a.get("pos") == "noun" and a.get("prc2") in ("0", "na"))
        # hindari analisis singkatan jika ada analisis biasa
        if k.a.get("pos") == "abbrev":
            k.pilih(lambda a: a.get("pos") in ("verb", "noun", "adj", "noun_prop", "prep", "conj_sub", "verb_pseudo"))

    # ---------- penguraian ----------
    def urai(self) -> list[Unit]:
        for i, k in enumerate(self.kata):
            self.pilih_kandidat(i, k)
            self.urai_kata(i, k)
        self.tutup_klausa()
        return self.unit

    def tutup_klausa(self):
        if self.fiil is not None and not self.fail_terisi and self.fiil.peran != "kana":
            self.fiil_mustatir(self.fiil)
        self.fiil = None

    def fiil_mustatir(self, f: Unit):
        a = f.a
        if f.amil == "kana_fiil":
            return
        kunci = (a.get("per"), a.get("gen"), a.get("num"))
        taqdir = L.MUSTATIR.get(kunci) or L.MUSTATIR.get((a.get("per"), "m", a.get("num"))) or "هو"
        wajib = a.get("asp") == "c" or (a.get("asp") == "i" and a.get("per") in ("1", "2"))
        jenis_ar = "وجوبًا" if wajib else "جوازًا"
        jenis_id = "wajib" if wajib else "jawaz"
        nama = "نائب الفاعل" if a.get("vox") == "p" else "الفاعل"
        nama_id = "naibul fa'il" if a.get("vox") == "p" else "fa'il"
        f.tambahan.append((f"و{nama} ضمير مستتر {jenis_ar} تقديره ({taqdir})",
                           f"{nama_id}-nya dhamir mustatir ({jenis_id}), taqdirnya ({taqdir})"))
        self.fail_terisi = True

    def urai_kata(self, i: int, k: Kata):
        g0 = k.gundul
        if (g0.startswith("ل") and g0[1:] in L.HURUF_JAR and self.nawasikh and self.nawasikh[0] == "inna"
                and self.nawasikh_isim and not self.nawasikh_khabar):
            self.tambah(Unit("لَ", "huruf", k, {}, mabni=True, fungsi=("اللام المزحلقة للتوكيد", "lam muzahlaqah (penguat)"),
                             bina="fath", kata_ke=i))
            from .morfologi import HARAKAT
            jar = k.asli.lstrip("ل").lstrip(HARAKAT)
            u = self.tambah(Unit(jar, "huruf", k, {}, mabni=True, amil=g0[1:], fungsi=("حرف جر", "huruf jar"),
                                 bina=_bina_huruf(jar), kata_ke=i))
            self.tunggu_jar = u
            return
        a = k.a
        pro, inti, enk = segmen(a)
        inti_teks = "".join(t for t, _ in inti) or k.asli
        inti_gundul = _gundul(inti_teks)

        # 1) proklitik
        ada_athaf = False
        for teks, tag in pro:
            if tag in ("CONJ", "SUB_CONJ", "PART"):
                ada_athaf = True
                self.proklitik_athaf(teks, a, i)
            elif tag in ("PREP", "EMPHATIC_PART", "RC_PART") and self.inna_khabar_muqaddam and not self.nawasikh_isim:
                self.tambah(Unit(teks, "huruf", k, a, mabni=True, fungsi=("اللام المزحلقة للتوكيد", "lam muzahlaqah (penguat)"),
                                 bina="fath", kata_ke=i))
            elif tag == "PREP":
                u = self.tambah(Unit(teks, "huruf", k, a, mabni=True, amil=_nama_klitik_jar(a),
                                     fungsi=("حرف جر", "huruf jar"), bina="kasr" if "ِ" in teks else "fath", kata_ke=i))
                self.tunggu_jar = u
            elif tag == "FUT_PART":
                self.tambah(Unit(teks, "huruf", k, a, mabni=True, fungsi=("حرف استقبال", "huruf istiqbal"),
                                 bina="fath", kata_ke=i))
            elif tag in ("JUS_PART",):
                self.tambah(Unit(teks, "huruf", k, a, mabni=True, fungsi=("لام الأمر، حرف جزم", "lam amr, huruf jazm"),
                                 bina="kasr", kata_ke=i))
                self.tunggu_mood = ("jazm", "لام الأمر")
            elif tag in ("EMPHATIC_PART", "RC_PART"):
                self.tambah(Unit(teks, "huruf", k, a, mabni=True, fungsi=("لام التوكيد", "lam taukid"),
                                 bina="fath", kata_ke=i))
            elif tag in ("INTERROG_PART",):
                self.tambah(Unit(teks, "huruf", k, a, mabni=True, fungsi=("حرف استفهام", "huruf istifham"),
                                 bina="fath", kata_ke=i))
            else:
                self.tambah(Unit(teks, "huruf", k, a, mabni=True, fungsi=(tag, tag), bina="fath", kata_ke=i))

        # 2) inti kata
        pos = a.get("pos", "")
        g = lemma_gundul(a) if pos.startswith(("prep", "part", "conj", "verb_pseudo", "pron")) else inti_gundul
        bare = _gundul(inti_teks)

        if pos == "prep" or (bare in L.HURUF_JAR and pos in ("prep", "noun")):
            u = self.tambah(Unit(inti_teks, "huruf", k, a, mabni=True, amil=bare, fungsi=("حرف جر", "huruf jar"),
                                 bina=_bina_huruf(inti_teks), kata_ke=i))
            self.tunggu_jar = u
        elif bare in L.INNA and pos in ("verb_pseudo", "conj_sub", "conj") and "ّ" in a.get("diac", "") + k.asli or (
                bare in L.INNA and pos == "verb_pseudo"):
            self.tutup_klausa_jika_perlu(ada_athaf)
            nama = L.INNA[bare]
            u = self.tambah(Unit(inti_teks, "huruf", k, a, mabni=True, amil=nama,
                                 fungsi=("حرف توكيد ونصب" if nama in ("إنّ", "أنّ") else "حرف ناسخ ينصب الاسم ويرفع الخبر",
                                         "huruf taukid dan nashab" if nama in ("إنّ", "أنّ") else "huruf nasikh"),
                                 bina="fath", kata_ke=i))
            self.reset_klausa()
            self.nawasikh = ("inna", u)
        elif bare in L.NAWASHIB and pos in ("conj_sub", "part", "part_neg", "part_fut", "conj") and not (bare == "أن" and "ّ" in a.get("diac", "")):
            self.tambah(Unit(inti_teks, "huruf", k, a, mabni=True, amil=L.NAWASHIB[bare],
                             fungsi=("حرف مصدري ونصب" if bare == "أن" else "حرف نفي ونصب واستقبال" if bare == "لن" else "حرف نصب",
                                     "huruf mashdari dan nashab" if bare == "أن" else "huruf nafi, nashab, dan istiqbal" if bare == "لن" else "huruf nashab"),
                             bina="sukun", kata_ke=i))
            self.tunggu_mood = ("nashb", L.NAWASHIB[bare])
        elif bare in L.JAWAZIM and pos.startswith(("part", "conj", "adv")):
            self.tambah(Unit(inti_teks, "huruf", k, a, mabni=True, amil=L.JAWAZIM[bare],
                             fungsi=("حرف نفي وجزم وقلب", "huruf nafi, jazm, dan qalb"), bina="sukun", kata_ke=i))
            self.tunggu_mood = ("jazm", L.JAWAZIM[bare])
        elif bare in ("ثم", "أو", "بل", "أم") and pos.startswith("conj"):
            self.tambah(Unit(inti_teks, "huruf", k, a, mabni=True, fungsi=("حرف عطف", "huruf 'athaf"),
                             bina="fath" if bare == "ثم" else "sukun", kata_ke=i))
            self.tunggu_athaf = self.isim_terakhir()
        elif bare == "يا":
            self.tambah(Unit(inti_teks, "huruf", k, a, mabni=True, fungsi=("حرف نداء", "huruf nida'"), bina="sukun", kata_ke=i))
            self.tunggu_munada = True
        elif bare == "لا" and self._berikut_mudhari_mukhathab(i):
            self.tambah(Unit(inti_teks, "huruf", k, a, mabni=True, amil="لا الناهية",
                             fungsi=("لا الناهية، حرف جزم", "la nahiyah, huruf jazm"), bina="sukun", kata_ke=i))
            self.tunggu_mood = ("jazm", "لا الناهية")
        elif bare in L.HURUF_LAIN and (pos.startswith(("part", "conj", "adv", "interj")) or bare in ("قد", "هل", "سوف")):
            fa, fi = L.HURUF_LAIN[bare]
            self.tambah(Unit(inti_teks, "huruf", k, a, mabni=True, fungsi=(fa, fi), bina=_bina_huruf(inti_teks), kata_ke=i))
        elif _fiil(a):
            self.urai_fiil(i, k, a, inti_teks, inti_gundul, ada_athaf)
        else:
            self.urai_isim(i, k, a, inti_teks, inti_gundul, ada_athaf)

        # 3) enklitik
        if enk is not None:
            self.urai_enklitik(i, k, a, enk)

    def _berikut_mudhari_mukhathab(self, i: int) -> bool:
        """لا + fi'il mudhari' orang kedua dibaca la nahiyah (larangan). Ini pilihan bawaan; bisa juga la nafiyah."""
        if i + 1 >= len(self.kata):
            return False
        b = self.kata[i + 1]
        if b.berharakat_input and b.asli[-1] == "\u064f":   # berakhir dhammah: jelas marfu', jadi nafiyah
            return False
        return b.ada(lambda a: _fiil(a) and a.get("asp") == "i" and a.get("per") == "2")

    def tutup_klausa_jika_perlu(self, ada_athaf: bool):
        if self.unit:
            self.tutup_klausa()

    def proklitik_athaf(self, teks: str, a: dict, i: int):
        awal = not self.unit
        if awal:
            fungsi = ("حرف استئناف", "huruf isti'naf")
        else:
            fungsi = ("حرف عطف", "huruf 'athaf")
        self.tambah(Unit(teks, "huruf", None, a, mabni=True, fungsi=fungsi, bina="fath", kata_ke=i))
        if not awal:
            self.tunggu_athaf = self.isim_terakhir()

    # ---------- fi'il ----------
    def urai_fiil(self, i, k, a, inti_teks, inti_gundul, ada_athaf):
        lemma = lemma_gundul(a)
        is_kana = lemma in L.KANA or lemma == "ليس" or lemma.startswith("لي")
        is_kana = is_kana and lemma in L.KANA | {"ليس"}
        # fi'il dalam posisi khabar mubtada' (jumlah fi'liyah sebagai khabar)
        jadi_khabar = (self.mubtada is not None and not self.khabar_terisi and not ada_athaf and not self.shilah
                       and (self.fiil is None or self.fiil_shilah))
        jadi_khabar_inna = (self.nawasikh and self.nawasikh[0] == "inna" and self.nawasikh_isim and not self.nawasikh_khabar)
        jadi_shilah = self.shilah
        sebelum = self.unit[-1] if self.unit else None
        jadi_naat = (not jadi_khabar and not jadi_shilah and not ada_athaf and sebelum is not None
                     and sebelum.kelas == "isim" and sebelum.kata_ke == i - 1 and not sebelum.mabni
                     and not _ma_rifah(sebelum) and sebelum.kasus is not None)
        if jadi_naat:
            jadi_khabar_inna = False
        if not jadi_khabar and not jadi_khabar_inna and not jadi_shilah and not jadi_naat:
            self.tutup_klausa()
            if ada_athaf:
                self.tunggu_athaf = None
            self.reset_klausa()
        else:
            self.tutup_klausa()
        u = Unit(inti_teks, "fiil", k, a, inti_gundul=inti_gundul, kata_ke=i)
        if a.get("asp") == "i":
            if self.tunggu_mood:
                u.kasus, u.amil = self.tunggu_mood
                self.tunggu_mood = None
            else:
                u.kasus = "raf"
        else:
            u.mabni = True
        if is_kana:
            u.peran = "kana"
            u.amil = "kana_fiil"
        self.tambah(u)
        if jadi_khabar:
            u.tambahan.append(("والجملة الفعلية في محل رفع خبر المبتدأ",
                               "jumlah fi'liyah ini menempati kedudukan rafa' sebagai khabar mubtada'"))
            self.khabar_terisi = True
        elif jadi_khabar_inna:
            u.tambahan.append((f"والجملة الفعلية في محل رفع خبر {self.nawasikh[1].amil}",
                               f"jumlah fi'liyah ini menempati kedudukan rafa' sebagai khabar {self.nawasikh[1].amil}"))
            self.nawasikh_khabar = True
        elif jadi_naat:
            from .alamat import KASUS_MAHAL
            u.tambahan.append((f"والجملة الفعلية في محل {KASUS_MAHAL[sebelum.kasus]} نعت لـ({sebelum.teks})",
                               f"jumlah fi'liyah ini menempati kedudukan {sebelum.kasus} sebagai na'at untuk ({sebelum.teks})"))
        elif jadi_shilah:
            u.tambahan.append(("والجملة الفعلية صلة الموصول لا محل لها من الإعراب",
                               "jumlah fi'liyah ini shilah maushul, tidak punya kedudukan i'rab"))
            self.shilah = False
        elif ada_athaf and len(self.unit) > 1:
            u.tambahan.append(("والجملة معطوفة على ما قبلها", "jumlah ini di-'athaf-kan pada jumlah sebelumnya"))

        self.fiil = u
        self.fiil_shilah = jadi_shilah
        self.fail_terisi = False
        self.jumlah_maful = 0
        self.fail_wajib_mustatir = a.get("asp") == "c" or (a.get("asp") == "i" and a.get("per") in ("1", "2"))
        if is_kana:
            self.nawasikh = ("kana", u)
            self.nawasikh_isim = False
            self.nawasikh_khabar = False
            self.fail_terisi = True  # kana tidak punya fa'il
            u.amil = "kana_fiil"

        fb = fail_bariz(a)
        if fb is not None:
            nama, bina = fb
            peran = "isim_kana" if is_kana else ("naibul_fail" if a.get("vox") == "p" else "fail")
            akhiran = _teks_akhiran_subjek(a) or nama
            d = Unit(akhiran, "dhamir", k, a, peran=peran, kasus="raf", mabni=True, jenis_mabni="dhamir",
                     nama_dhamir=nama, bina=bina, kata_ke=i, amil=_nama_kana(a) if is_kana else None, nama_saja=True)
            self.tambah(d)
            self.fail_terisi = True
            if is_kana:
                self.nawasikh_isim = True
        elif jadi_khabar or jadi_shilah or jadi_khabar_inna or jadi_naat:
            # fa'il kembali ke mubtada': dhamir mustatir, isim sesudahnya menjadi maf'ul
            self.fiil_mustatir(u)
        elif self.fail_wajib_mustatir:
            self.fiil_mustatir(u)

    # ---------- isim ----------
    def urai_isim(self, i, k, a, inti_teks, inti_gundul, ada_athaf):
        u = Unit(inti_teks, "isim", k, a, inti_gundul=inti_gundul, kata_ke=i)
        bare = _gundul(inti_teks)
        bare_tanpa_al = bare[2:] if bare.startswith("ال") else bare
        if bare in L.DHAMIR_MUNFASHIL:
            u.kelas, u.mabni, u.jenis_mabni = "dhamir", True, "dhamir"
            u.nama_dhamir = "ضمير منفصل"
        elif bare in L.ISIM_ISYARAH:
            u.mabni, u.jenis_mabni = True, "isyarah"
        elif bare in L.ISIM_MAUSHUL or a.get("pos") == "pron_rel":
            u.mabni, u.jenis_mabni = True, "maushul"
        sebelum = self.unit[-1] if self.unit else None
        sebelum_isim = sebelum if (sebelum is not None and sebelum.kelas in ("isim",) and sebelum.kata_ke == i - 1) else None

        peran, kasus = None, None
        # a) majrur oleh huruf jar
        if self.tunggu_jar is not None:
            jar = self.tunggu_jar
            peran, kasus = "majrur", "jarr"
            u.amil = jar.amil
            self.tunggu_jar = None
            if not self.unit or (self.fiil is None and self.mubtada is None and self.nawasikh is None and not self.awal_jar
                                 and jar.kata_ke == 0):
                self.awal_jar = u
            elif self.mubtada is not None and not self.khabar_terisi and not ada_athaf:
                u.tambahan.append(("والجار والمجرور متعلقان بمحذوف خبر المبتدأ",
                                   "jar-majrur ini terkait dengan khabar yang dibuang (syibh jumlah sebagai khabar)"))
                self.khabar_terisi = True
            elif self.nawasikh and self.nawasikh[0] == "inna" and self.nawasikh_isim and not self.nawasikh_khabar:
                u.tambahan.append((f"والجار والمجرور متعلقان بمحذوف خبر {self.nawasikh[1].amil}",
                                   f"jar-majrur ini terkait dengan khabar {self.nawasikh[1].amil} yang dibuang"))
                self.nawasikh_khabar = True
            elif self.nawasikh and self.nawasikh[0] == "inna" and not self.nawasikh_isim and not self.nawasikh_khabar:
                u.tambahan.append((f"والجار والمجرور متعلقان بمحذوف خبر {self.nawasikh[1].amil} مقدم",
                                   f"jar-majrur ini terkait dengan khabar {self.nawasikh[1].amil} muqaddam yang dibuang"))
                self.nawasikh_khabar = True
                self.inna_khabar_muqaddam = True
            elif self.fiil is not None:
                u.tambahan.append(("والجار والمجرور متعلقان بالفعل", "jar-majrur ini terkait dengan fi'il"))
        # b) munada
        elif self.tunggu_munada:
            peran, kasus = "munada", None
            self.tunggu_munada = False
        # c) idhafah: isim sebelumnya belum ber-al dan tidak bertanwin, kata ini ma'rifah/isim biasa
        elif (sebelum_isim is not None and not ada_athaf and sebelum_isim.a.get("prc0") != "Al_det"
              and sebelum_isim.a.get("enc0") in ("0", "na", None) and not sebelum_isim.mabni
              and sebelum_isim.a.get("pos") != "noun_prop" and _bisa_mudhaf(sebelum_isim, a)):
            peran, kasus = "mudhaf_ilaih", "jarr"
            sebelum_isim.mudhaf = True
        # d0) badal setelah isim isyarah: هذا الكتابُ
        elif (sebelum is not None and sebelum.jenis_mabni == "isyarah" and a.get("prc0") == "Al_det"
              and sebelum.kata_ke == i - 1 and not ada_athaf):
            peran, kasus = "badal", sebelum.kasus
            u.rujukan = sebelum
        # d1) isim maushul sesudah isim ma'rifah: na'at, lalu shilah
        elif (sebelum is not None and sebelum.kelas == "isim" and sebelum.kata_ke == i - 1 and not ada_athaf
              and u.jenis_mabni == "maushul" and _ma_rifah(sebelum) and not sebelum.mabni):
            peran, kasus = "naat", sebelum.kasus
            u.rujukan = sebelum
            self.shilah = True
        # d) na'at: kata sifat yang sesuai ma'rifah/nakirah dengan isim sebelumnya
        elif (sebelum is not None and sebelum.kelas in ("isim",) and sebelum.kata_ke == i - 1 and not ada_athaf
              and wazan_sifat(a) and _ma_rifah_kata(a) == _ma_rifah(sebelum) and _cocok_jenis(sebelum.a, a)
              and not (sebelum.peran == "mubtada" and not _ma_rifah_kata(a))
              and not (sebelum.peran == "isim_inna" and not _ma_rifah_kata(a))
              and not (sebelum.peran == "fail" and _ma_rifah_kata(a) and a.get("pos") != "adj"
                       and not a.get("lex", "").startswith("مُ"))):
            target = sebelum
            while target.peran in ("mudhaf_ilaih",) and _ma_rifah_kata(a) and target.rujukan is None:
                break
            peran, kasus = "naat", target.kasus
            u.rujukan = target
        # f) ma'thuf
        elif ada_athaf or self.tunggu_athaf is not None:
            target = self.tunggu_athaf or self.isim_terakhir()
            if target is not None:
                peran, kasus = "mathuf", target.kasus
                u.rujukan = target
            self.tunggu_athaf = None
        # g) nawasikh
        elif self.nawasikh is not None and (not self.nawasikh_isim or not self.nawasikh_khabar):
            jenis, amil = self.nawasikh
            if jenis == "inna":
                if not self.nawasikh_isim:
                    peran, kasus, self.nawasikh_isim = "isim_inna", "nashb", True
                    if self.inna_khabar_muqaddam:
                        u.tambahan.append(("مؤخر", "muakhkhar (diletakkan di belakang)"))
                else:
                    peran, kasus, self.nawasikh_khabar = "khabar_inna", "raf", True
                u.amil = amil.amil
            else:
                if not self.nawasikh_isim:
                    peran, kasus, self.nawasikh_isim = "isim_kana", "raf", True
                else:
                    peran, kasus, self.nawasikh_khabar = "khabar_kana", "nashb", True
                u.amil = _nama_kana(amil.a)
        # h) setelah fi'il: fa'il lalu maf'ul / zharaf / hal / maf'ul muthlaq
        elif self.fiil is not None:
            f = self.fiil
            if not self.fail_terisi and not self.fail_wajib_mustatir:
                peran = "naibul_fail" if f.a.get("vox") == "p" else "fail"
                kasus = "raf"
                self.fail_terisi = True
            elif (bare_tanpa_al in L.ZHARAF_ZAMAN | L.ZHARAF_MAKAN or lemma_gundul(a) in L.ZHARAF_ZAMAN | L.ZHARAF_MAKAN
                  or a.get("pos") == "adv"):
                peran, kasus = "zharaf", "nashb"
                if bare_tanpa_al in L.ZHARAF_ZAMAN or lemma_gundul(a) in L.ZHARAF_ZAMAN:
                    u.tambahan.append(("وهو ظرف زمان متعلق بالفعل", "zharaf zaman, terkait dengan fi'il"))
                else:
                    u.tambahan.append(("وهو ظرف مكان متعلق بالفعل", "zharaf makan, terkait dengan fi'il"))
            elif (not _ma_rifah_kata(a) and a.get("root") and a.get("root") == f.a.get("root")
                  and a.get("pos") == "noun"):
                peran, kasus = "maful_muthlaq", "nashb"
            elif not _ma_rifah_kata(a) and wazan_sifat(a) and (a.get("pos") == "adj" or a.get("lex", "").startswith("مُ")
                                                                or _wazan_fail(a)):
                peran, kasus = "hal", "nashb"
            else:
                peran, kasus = "maful_bih", "nashb"
                self.jumlah_maful += 1
        # i) jumlah ismiyah
        elif self.awal_jar is not None and self.mubtada is None:
            peran, kasus = "mubtada_muakhkhar", "raf"
            self.mubtada = u
            self.khabar_terisi = True
            self.awal_jar.tambahan.append(("والجار والمجرور متعلقان بمحذوف خبر مقدم",
                                           "jar-majrur ini terkait dengan khabar muqaddam yang dibuang"))
        elif self.mubtada is None:
            peran, kasus = "mubtada", "raf"
            self.mubtada = u
            if u.jenis_mabni == "maushul":
                self.shilah = True
        elif not self.khabar_terisi:
            peran, kasus = "khabar", "raf"
            self.khabar_terisi = True
        else:
            peran, kasus = "tidak_jelas", None

        u.peran, u.kasus = peran, kasus
        if u.jenis_mabni == "maushul" and peran not in ("mubtada",):
            self.shilah = True
        self.tambah(u)

    def urai_enklitik(self, i, k, a, enk):
        teks, tag = enk
        enc0 = a.get("enc0", "")
        induk = self.unit[-1]
        d = Unit(teks, "dhamir", k, a, mabni=True, jenis_mabni="dhamir", kata_ke=i)
        from .alamat import info_enklitik
        d.nama_dhamir, d.bina = info_enklitik(enc0)
        if induk.kelas == "huruf" and induk.fungsi and induk.fungsi[0] == "حرف جر":
            d.peran, d.kasus, d.amil = "majrur", "jarr", induk.amil
            self.tunggu_jar = None
        elif induk.kelas == "huruf" and induk.amil in L.INNA.values():
            d.peran, d.kasus, d.amil = "isim_inna", "nashb", induk.amil
            self.nawasikh_isim = True
        elif induk.kelas in ("fiil", "dhamir") and (tag.startswith(("PVSUFF_DO", "IVSUFF_DO", "CVSUFF_DO")) or "dobj" in enc0):
            d.peran, d.kasus = "maful_bih", "nashb"
            self.jumlah_maful += 1
        else:
            induk.mudhaf = True
            d.peran, d.kasus = "mudhaf_ilaih", "jarr"
        self.tambah(d)


def wazan_sifat(a: dict) -> bool:
    """Perkiraan: lemma berwazan isim fa'il/maf'ul/shifah musyabbahah (مُفْعِل، فاعِل، فَعِيل، ...)."""
    if a.get("pos") == "adj":
        return True
    if a.get("pos") != "noun":
        return False
    lex = a.get("lex", "")
    g = lemma_gundul(a)
    if lex.startswith("مُ") and len(g) >= 4:
        return True
    if len(g) == 4 and g[2] == "ي" and "َ" in lex[:3]:   # فَعِيل
        return True
    return _wazan_fail(a)


def _wazan_fail(a: dict) -> bool:
    """Isim fa'il tsulatsi (فاعِل): huruf kedua alif, huruf ketiga berharakat kasrah."""
    lex = a.get("lex", "")
    g = lemma_gundul(a)
    return len(g) == 4 and g[1] == "ا" and "ِ" in lex


def _bisa_mudhaf(sebelum: Unit, a: dict) -> bool:
    """Isim nakirah tanpa tanwin diikuti isim (bukan sifat nakirah) dibaca idhafah."""
    if not _ma_rifah_kata(a) and wazan_sifat(a):
        return False
    if sebelum.a.get("stt") == "c":
        return True
    if sebelum.kata and sebelum.kata.berharakat_input:
        akhir = sebelum.kata.asli[-1]
        if akhir in "ًٌٍ":  # bertanwin: bukan mudhaf
            return False
    if a.get("pos") == "adj" and not _ma_rifah_kata(a):
        return False
    if sebelum.peran in ("khabar",) and a.get("pos") == "adj":
        return False
    return a.get("pos", "").startswith(("noun", "adj")) and (_ma_rifah_kata(a) or a.get("pos") == "noun")


def _cocok_jenis(induk: dict, a: dict) -> bool:
    """Na'at mengikuti man'ut dalam mudzakkar/mu'annats; jamak taksir tak berakal boleh disifati mu'annats."""
    gi, ga = induk.get("gen"), a.get("gen")
    if gi in (None, "na", "u") or ga in (None, "na", "u") or gi == ga:
        return True
    return induk.get("num") == "p" and induk.get("form_num") == "s" and ga == "f"


def _teks_akhiran_subjek(a: dict) -> str:
    """Huruf dhamir fa'il yang menempel, diambil dari segmen bw (misalnya وا، تُ، نا)."""
    from .morfologi import HARAKAT
    for s in a.get("bw", "").split("+"):
        if "_SUBJ:" in s and "/" in s:
            teks = s.split("/")[0]
            if s.split("/")[1].startswith("IV") and len(teks.strip(HARAKAT)) and teks.strip(HARAKAT).endswith("ن") \
                    and teks.strip(HARAKAT) not in ("ن",):
                teks = teks.strip(HARAKAT)[:-1]   # ون/ان: nun-nya tanda i'rab, bukan dhamir
            return teks.strip(HARAKAT) or ""
    return ""


def _nama_kana(a: dict) -> str:
    lemma = lemma_gundul(a)
    peta = {"كان": "كان", "أصبح": "أصبح", "أضحى": "أضحى", "أمسى": "أمسى", "ظل": "ظلّ", "بات": "بات",
            "صار": "صار", "ليس": "ليس", "زال": "ما زال", "دام": "ما دام"}
    return peta.get(lemma, lemma)


def _nama_klitik_jar(a: dict) -> str:
    return {"bi_prep": "الباء", "li_prep": "اللام", "ka_prep": "الكاف", "wa_prep": "واو القسم",
            "ta_prep": "تاء القسم"}.get(a.get("prc1"), "حرف الجر")


def _gundul(teks: str) -> str:
    from camel_tools.utils.dediac import dediac_ar
    return dediac_ar(teks)


def _bina_huruf(teks: str) -> str:
    from .alamat import harakat_akhir
    tetap = {"من": "sukun", "إلى": "sukun", "عن": "sukun", "على": "sukun", "في": "sukun", "حتى": "sukun",
             "قد": "sukun", "هل": "sukun", "لا": "sukun", "ما": "sukun", "إلا": "sukun", "سوف": "fath",
             "رب": "fath", "منذ": "dhamm", "مذ": "sukun", "نعم": "sukun", "بلى": "sukun", "كلا": "sukun"}
    return tetap.get(_gundul(teks), harakat_akhir(teks))
