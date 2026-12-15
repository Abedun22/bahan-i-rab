"""Gabungkan morfologi + nahwu, lalu susun kalimat i'rab berbahasa Arab dan Indonesia."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from camel_tools.utils.dediac import dediac_ar

from .alamat import (BINA_AR, BINA_ID, KASUS_AR, KASUS_ID, KASUS_ID_TANDA, KASUS_MAHAL, KASUS_MASDAR,
                     TANDA_ID, bina_amr, bina_madhi, harakat_akhir, latin, mamnu_sharf, tanda_isim, tanda_mudhari,
                     afal_khamsah, mutal_akhir, nun_niswah)
from .morfologi import HARAKAT
from .morfologi import analisis_kalimat, segmen
from .nahwu import KASUS_PERAN, PERAN, Pengurai, Unit

CAS = {"raf": "n", "nashb": "a", "jarr": "g"}
MOD = {"raf": "i", "nashb": "s", "jazm": "j"}


@dataclass
class HasilKata:
    kata_ke: int
    teks: str
    irab_ar: str
    irab_id: str
    peran: str | None
    kasus: str | None
    peringatan: str | None = None
    nama_saja: bool = False   # unit tanpa teks sendiri (fa'il dhamir yang menempel pada fi'il)


def _beri_harakat(u: Unit) -> str | None:
    """Pilih ulang analisis agar harakat akhir sesuai kasus. Kembalikan peringatan bila bertentangan dengan input."""
    if u.kata is None or u.mabni or u.kasus is None:
        return None
    a0 = u.a
    sama = lambda a: (a.get("lex") == a0.get("lex") and a.get("pos") == a0.get("pos")
                      and a.get("prc1") == a0.get("prc1") and a.get("prc2") == a0.get("prc2")
                      and a.get("enc0") == a0.get("enc0"))
    if u.kelas == "isim" and u.kasus in CAS:
        if u.mudhaf and a0.get("enc0") in ("0", "na"):
            stt = "c"
        elif a0.get("prc0") == "Al_det":
            stt = "d"
        elif a0.get("enc0") not in ("0", "na", None):
            stt = a0.get("stt")
        else:
            stt = "i"
        syarat = lambda a: sama(a) and a.get("cas") == CAS[u.kasus] and (a.get("stt") == stt or stt in ("u", "na", None))
    elif u.kelas == "fiil" and u.kasus in MOD:
        syarat = lambda a: sama(a) and a.get("mod") == MOD[u.kasus] and a.get("per") == a0.get("per") \
            and a.get("num") == a0.get("num") and a.get("gen") == a0.get("gen")
    else:
        return None
    if u.kata.pilih(syarat):
        u.a = u.kata.a
        _, inti, _ = segmen(u.a)
        u.teks = "".join(t for t, _ in inti) or u.teks
        return None
    if u.kata.berharakat_input and u.a.get("cas") not in {"u", None, "na", CAS.get(u.kasus)}:
        return (f"Harakat yang ditulis untuk «{u.kata.asli}» tidak sesuai dengan kedudukannya "
                f"({KASUS_ID.get(u.kasus)}). Periksa lagi harakat akhirnya.")
    return None


def _nama_peran(u: Unit) -> tuple[str, str]:
    ar, id_ = PERAN.get(u.peran or "tidak_jelas", PERAN["tidak_jelas"])
    amil = u.amil or ""
    return ar.format(amil=amil), id_.format(amil=latin(amil))


def _kalimat(u: Unit) -> tuple[str, str]:
    # ---- huruf ----
    if u.kelas == "huruf":
        fa, fi = u.fungsi or ("حرف", "huruf")
        b = u.bina or "sukun"
        return (f"{fa} مبني على {BINA_AR[b]} لا محل له من الإعراب",
                f"{fi}, mabni 'ala {BINA_ID[b]}, tidak punya kedudukan i'rab")

    # ---- fi'il ----
    if u.kelas == "fiil":
        asp = u.a.get("asp")
        naqish = " ناقص" if u.amil == "kana_fiil" else ""
        naqish_id = " naqish" if u.amil == "kana_fiil" else ""
        if asp == "p":
            b = bina_madhi(u.a, u.inti_gundul)
            return f"فعل ماض{naqish} {b}", f"fi'il madhi{naqish_id}, {_bina_id(b)}"
        if asp == "c":
            b = bina_amr(u.a, u.inti_gundul)
            return f"فعل أمر {b}", f"fi'il amr, {_bina_id(b)}"
        kasus = u.kasus or "raf"
        tanda, ket = tanda_mudhari(u.a, kasus, u.inti_gundul)
        if tanda is None:
            return f"فعل مضارع{naqish} {ket}", f"fi'il mudhari'{naqish_id}, mabni 'ala sukun karena bersambung dengan nun niswah"
        sebab_ar = "لتجرده من الناصب والجازم" if kasus == "raf" else f"بـ({u.amil})"
        sebab_id = "karena tidak didahului 'amil nashab atau jazm" if kasus == "raf" else f"oleh {latin(u.amil)}"
        ar = f"فعل مضارع{naqish} {KASUS_AR[kasus]} {sebab_ar} وعلامة {KASUS_MASDAR[kasus]} {tanda} {ket}"
        id_ = (f"fi'il mudhari'{naqish_id}, {KASUS_ID[kasus]} {sebab_id}, tanda {KASUS_ID_TANDA[kasus]}-nya "
               f"{TANDA_ID.get(tanda, tanda)}{_ket_id(ket)}")
        return ar, id_

    nama_ar, nama_id = _nama_peran(u)

    # ---- isim/dhamir mabni ----
    if u.mabni:
        jenis_ar = {"dhamir": "ضمير", "isyarah": "اسم إشارة", "maushul": "اسم موصول"}.get(u.jenis_mabni, "اسم مبني")
        jenis_id = {"dhamir": "dhamir", "isyarah": "isim isyarah", "maushul": "isim maushul"}.get(u.jenis_mabni, "isim mabni")
        if u.jenis_mabni == "dhamir" and u.nama_dhamir and u.nama_dhamir != "ضمير منفصل":
            jenis_ar = f"{u.nama_dhamir} ضمير متصل"
            jenis_id = f"{latin(u.nama_dhamir)}: dhamir muttashil"
        elif u.nama_dhamir == "ضمير منفصل":
            jenis_ar, jenis_id = "ضمير منفصل", "dhamir munfashil"
        b = u.bina or harakat_akhir(u.a.get("diac", u.teks) if u.kelas == "isim" else u.teks)
        if u.jenis_mabni in ("isyarah", "maushul") and u.kelas == "isim":
            b = _bina_isim_mabni(dediac_ar(u.teks))
        if u.kasus:
            tambahan_jar = f" بـ({u.amil})" if u.peran == "majrur" and u.amil else ""
            return (f"{jenis_ar} مبني على {BINA_AR[b]} في محل {KASUS_MAHAL[u.kasus]} {nama_ar}{tambahan_jar}",
                    f"{jenis_id}, mabni 'ala {BINA_ID[b]}, menempati kedudukan {KASUS_ID_TANDA[u.kasus]} sebagai {nama_id}"
                    + (f" oleh {latin(u.amil)}" if u.peran == "majrur" and u.amil else ""))
        if u.peran == "munada":
            return (f"منادى مبني على {BINA_AR[b]} في محل نصب", f"munada, mabni 'ala {BINA_ID[b]}, menempati kedudukan nashab")
        return f"{jenis_ar} مبني على {BINA_AR[b]}", f"{jenis_id}, mabni 'ala {BINA_ID[b]}"

    # ---- munada mu'rab sederhana ----
    if u.peran == "munada":
        if u.a.get("stt") == "c" or u.mudhaf:
            return ("منادى منصوب وعلامة نصبه الفتحة الظاهرة على آخره وهو مضاف",
                    "munada mudhaf, manshub, tanda nashabnya fathah zhahirah")
        return ("منادى مبني على الضم في محل نصب", "munada mufrad 'alam/nakirah maqshudah, mabni 'ala dhamm, menempati kedudukan nashab")

    # ---- isim mu'rab ----
    if u.kasus is None:
        return (f"{nama_ar}", f"{nama_id}: kedudukannya belum bisa ditentukan oleh purwarupa ini")
    tanda, ket = tanda_isim(u.a, u.kasus, dediac_ar(u.teks), u.mudhaf)
    sebab = f" بـ({u.amil})" if u.peran == "majrur" and u.amil else ""
    if u.peran == "majrur":
        nama_ar = "اسم"
    sebab_id = f" oleh {latin(u.amil)}" if u.peran == "majrur" and u.amil else ""
    ikut = ""
    ikut_id = ""
    if u.peran in ("naat", "badal", "mathuf") and u.rujukan is not None:
        ikut = f" لـ({u.rujukan.teks})" if u.peran != "mathuf" else f" على ({u.rujukan.teks})"
        ikut_id = f" untuk ({u.rujukan.teks})" if u.peran != "mathuf" else f" pada ({u.rujukan.teks})"
    ar = f"{nama_ar}{ikut} {KASUS_AR[u.kasus]}{sebab} وعلامة {KASUS_MASDAR[u.kasus]} {tanda} {ket}"
    id_ = (f"{nama_id}{ikut_id}, {KASUS_ID[u.kasus]}{sebab_id}, tanda {KASUS_ID_TANDA[u.kasus]}-nya "
           f"{TANDA_ID.get(tanda, tanda)}{_ket_id(ket)}")
    if u.mudhaf:
        ar += "، وهو مضاف"
        id_ += "; ia mudhaf"
    return ar, id_


def _bina_isim_mabni(g: str) -> str:
    tabel = {"هذا": "sukun", "هذه": "kasr", "ذلك": "fath", "تلك": "fath", "هؤلاء": "kasr", "أولئك": "fath",
             "الذي": "sukun", "التي": "sukun", "الذين": "fath", "هنا": "sukun", "هناك": "fath", "ذا": "sukun"}
    return tabel.get(g, "sukun")


def _bina_id(b: str) -> str:
    peta = [("الفتح المقدر", "mabni 'ala fath muqaddar"), ("الفتح", "mabni 'ala fath"), ("الضم", "mabni 'ala dhamm"),
            ("السكون", "mabni 'ala sukun"), ("حذف النون", "mabni 'ala hadzfin nun"),
            ("حذف حرف العلة", "mabni 'ala hadzfi harfil 'illah")]
    for k, v in peta:
        if k in b:
            return v
    return b


def _ket_id(ket: str) -> str:
    if "الظاهر" in ket:
        return " zhahirah (tampak)"
    if "التعذر" in ket:
        return " muqaddarah (dikira-kirakan) karena ta'adzdzur (mustahil diucapkan)"
    if "الثقل" in ket:
        return " muqaddarah karena tsiqal (berat diucapkan)"
    if "اشتغال المحل" in ket:
        return " muqaddarah karena tempatnya terisi harakat yang sesuai dengan ya' mutakallim"
    if "نيابة" in ket:
        return " sebagai pengganti (niyabah)"
    if "لأنه" in ket:
        return " karena " + {"مثنى": "mutsanna", "جمع مذكر سالم": "jamak mudzakkar salim",
                             "الأسماء الخمسة": "termasuk asma'ul khamsah",
                             "الأفعال الخمسة": "termasuk af'alul khamsah"}.get(
            ket.replace("لأنه من ", "").replace("لأنه ", ""), ket)
    return ""


TANWIN = {"raf": "\u064c", "nashb": "\u064b", "jarr": "\u064d"}
HARAKAT_KASUS = {"raf": "\u064f", "nashb": "\u064e", "jarr": "\u0650", "jazm": "\u0652"}


def _lengkapi_harakat(u: Unit) -> None:
    """Tambahkan harakat/tanwin akhir yang belum ditulis CAMeL, sesuai kasus hasil nahwu."""
    if u.mabni or u.kasus is None or not u.teks or u.kata is None:
        return
    t = u.teks
    if t[-1] in HARAKAT:
        # ganti harakat akhir yang bertentangan dengan kasus (kecuali input pengguna)
        if u.kata.berharakat_input:
            return
        t = t.rstrip(HARAKAT.replace("\u0651", ""))
    gundul = dediac_ar(t)
    if u.kelas == "fiil":
        if afal_khamsah(u.a) or nun_niswah(u.a) or mutal_akhir(gundul):
            return
        u.teks = t + HARAKAT_KASUS[u.kasus]
        return
    if u.kelas != "isim":
        return
    a = u.a
    if gundul.endswith(("ى",)) or (gundul.endswith("ي") and u.kasus != "nashb"):
        return
    from .alamat import jenis_isim
    j = jenis_isim(a)
    if j in ("mutsanna", "jms", "asma5", "mutakallim", "maqshur"):
        return
    nakirah = (a.get("prc0") != "Al_det" and not u.mudhaf and a.get("enc0") in ("0", "na", None)
               and a.get("pos") != "noun_prop" or (a.get("pos") == "noun_prop" and not mamnu_sharf(a, gundul)
                                                  and a.get("prc0") != "Al_det"))
    mamnu = mamnu_sharf(a, gundul, u.mudhaf)
    kas = u.kasus
    if nakirah and not mamnu and j != "jmus" or (j == "jmus" and nakirah):
        tanda = TANWIN[kas] if not (j == "jmus" and kas == "nashb") else TANWIN["jarr"]
        if kas == "nashb" and j != "jmus" and not gundul.endswith(("ة", "اء", "ا")):
            u.teks = t + tanda + "ا"
        elif kas == "nashb" and gundul.endswith("ا") and not gundul.endswith("اء"):
            u.teks = t[:-1] + tanda + "ا"
        else:
            u.teks = t + tanda
        return
    if mamnu and kas == "jarr":
        u.teks = t + "\u064e"
    elif j == "jmus" and kas == "nashb":
        u.teks = t + "\u0650"
    else:
        u.teks = t + HARAKAT_KASUS[kas]


def _tempel_harakat_klitik(unit: list[Unit]) -> None:
    """Harakat di awal enklitik (misalnya ِي) dipindah ke huruf sebelumnya."""
    for x, y in zip(unit, unit[1:]):
        if y.teks and y.teks[0] in HARAKAT and x.kata_ke == y.kata_ke:
            pindah = ""
            while y.teks and y.teks[0] in HARAKAT:
                pindah += y.teks[0]
                y.teks = y.teks[1:]
            x.teks = x.teks.rstrip(HARAKAT) + pindah


def kalimat_berharakat(hasil: list["HasilKata"]) -> str:
    kata: dict[int, str] = {}
    for h in hasil:
        if h.nama_saja:
            continue
        kata[h.kata_ke] = kata.get(h.kata_ke, "") + h.teks
    return " ".join(kata[k] for k in sorted(kata))


def irab_kalimat(teks: str) -> list[list[HasilKata]]:
    """I'rab teks. Hasil: daftar kalimat, tiap kalimat berisi daftar unit beserta i'rabnya."""
    kalimat = [s for s in re.split(r"[.!؟?؛\n]+", teks) if s.strip()]
    semua = []
    for s in kalimat:
        kata = analisis_kalimat(s)
        unit = Pengurai(kata).urai()
        hasil = []
        peringatan_unit = {id(u): _beri_harakat(u) for u in unit}
        for u in unit:
            _lengkapi_harakat(u)
        _tempel_harakat_klitik(unit)
        for u in unit:
            peringatan = peringatan_unit[id(u)]
            ar, id_ = _kalimat(u)
            for tar, tid in u.tambahan:
                ar += "، " + tar
                id_ += "; " + tid
            hasil.append(HasilKata(u.kata_ke, u.teks, ar, id_, u.peran, u.kasus, peringatan, u.nama_saja))
        semua.append(hasil)
    return semua


def ke_dict(hasil: list[list[HasilKata]]) -> list[list[dict]]:
    return [[asdict(h) for h in k] for k in hasil]
