"""Tanda i'rab (علامات الإعراب) dan bina', mengikuti bab-bab Al-Ajurumiyah."""
from __future__ import annotations

from .leksikon import ASMA_KHAMSAH
from .morfologi import lemma_gundul

KASUS_AR = {"raf": "مرفوع", "nashb": "منصوب", "jarr": "مجرور", "jazm": "مجزوم"}
KASUS_MASDAR = {"raf": "رفعه", "nashb": "نصبه", "jarr": "جره", "jazm": "جزمه"}
KASUS_MAHAL = {"raf": "رفع", "nashb": "نصب", "jarr": "جر", "jazm": "جزم"}
KASUS_ID = {"raf": "marfu'", "nashb": "manshub", "jarr": "majrur", "jazm": "majzum"}
KASUS_ID_TANDA = {"raf": "rafa'", "nashb": "nashab", "jarr": "jarr", "jazm": "jazm"}

BINA_AR = {"fath": "الفتح", "dhamm": "الضم", "kasr": "الكسر", "sukun": "السكون"}
BINA_ID = {"fath": "fath", "dhamm": "dhamm", "kasr": "kasr", "sukun": "sukun"}

TANDA_ID = {
    "الضمة": "dhammah", "الفتحة": "fathah", "الكسرة": "kasrah", "السكون": "sukun",
    "الألف": "alif", "الواو": "wawu", "الياء": "ya'", "ثبوت النون": "tetapnya nun",
    "حذف النون": "dibuangnya nun", "حذف حرف العلة": "dibuangnya huruf 'illah",
}

FATHAH, DHAMMAH, KASRAH, SUKUN = "َ", "ُ", "ِ", "ْ"


def harakat_akhir(diac: str) -> str:
    """Tebak harakat bina' dari huruf terakhir tulisan berharakat."""
    diac = diac.replace("ّ", "")
    if not diac:
        return "sukun"
    akhir = diac[-1]
    if akhir == FATHAH:
        return "fath"
    if akhir == DHAMMAH:
        return "dhamm"
    if akhir == KASRAH:
        return "kasr"
    return "sukun"


def jenis_isim(a: dict) -> str:
    """mufrad / mutsanna / jms / jmus / taksir / asma5 / maqshur / manqush / mutakallim."""
    bw = a.get("bw", "")
    lex = lemma_gundul(a)
    if a.get("enc0") == "1s_poss":
        return "mutakallim"
    if "_DU" in bw:
        return "mutsanna"
    if "NSUFF_MASC_PL" in bw:
        return "jms"
    if "NSUFF_FEM_PL" in bw:
        return "jmus"
    if lex in ASMA_KHAMSAH and a.get("num") == "s" and (a.get("stt") == "c" or a.get("enc0") not in ("0", "na", None)):
        return "asma5"
    if lex.endswith(("ى",)) or (lex.endswith("ا") and len(lex) >= 3 and a.get("pos") in ("noun", "adj", "noun_prop")):
        return "maqshur"
    if lex.endswith("ي") and a.get("pos") in ("noun", "adj") and len(lex) >= 4 and a.get("prc0") != "na":
        return "manqush"
    if a.get("num") == "p" and a.get("form_num") == "s":
        return "taksir"
    return "mufrad"


def mamnu_sharf(a: dict, teks_gundul: str, mudhaf: bool = False) -> bool:
    """Perkiraan isim ghairu munsharif. Hanya berlaku tanpa al dan bukan mudhaf."""
    if a.get("prc0") == "Al_det" or mudhaf or a.get("enc0") not in ("0", "na", None):
        return False
    lex = lemma_gundul(a)
    pos = a.get("pos")
    # shighat muntahal jumu' (مفاعل / مفاعيل)
    if a.get("num") == "p" and a.get("form_num") == "s" and len(teks_gundul) >= 5 and teks_gundul[2] == "ا":
        return True
    if pos == "noun_prop" and (teks_gundul.endswith("ة") or a.get("gen") == "f" or teks_gundul.endswith("ان")):
        return True
    if pos in ("adj", "noun_prop") and len(lex) == 4 and lex.startswith("أ"):
        return True
    if teks_gundul.endswith("اء") and a.get("gen") == "f" and pos == "adj":
        return True
    return False


def tanda_isim(a: dict, kasus: str, teks_gundul: str, mudhaf: bool = False) -> tuple[str, str]:
    """Kembalikan (tanda, keterangan) untuk isim mu'rab, misalnya ('الضمة', 'الظاهرة على آخره')."""
    j = jenis_isim(a)
    zhahir = "الظاهرة على آخره"
    if kasus == "raf":
        if j == "mutsanna":
            return "الألف", "لأنه مثنى"
        if j in ("jms",):
            return "الواو", "لأنه جمع مذكر سالم"
        if j == "asma5":
            return "الواو", "لأنه من الأسماء الخمسة"
    if kasus == "nashb":
        if j in ("mutsanna", "jms"):
            return "الياء", "لأنه " + ("مثنى" if j == "mutsanna" else "جمع مذكر سالم")
        if j == "asma5":
            return "الألف", "لأنه من الأسماء الخمسة"
        if j == "jmus":
            return "الكسرة", "نيابة عن الفتحة لأنه جمع مؤنث سالم"
    if kasus == "jarr":
        if j in ("mutsanna", "jms"):
            return "الياء", "لأنه " + ("مثنى" if j == "mutsanna" else "جمع مذكر سالم")
        if j == "asma5":
            return "الياء", "لأنه من الأسماء الخمسة"
        if mamnu_sharf(a, teks_gundul, mudhaf):
            return "الفتحة", "نيابة عن الكسرة لأنه ممنوع من الصرف"
    asal = {"raf": "الضمة", "nashb": "الفتحة", "jarr": "الكسرة"}[kasus]
    if j == "maqshur":
        return asal, "المقدرة على الألف منع من ظهورها التعذر"
    if j == "manqush" and kasus != "nashb":
        return asal, "المقدرة على الياء منع من ظهورها الثقل"
    if j == "mutakallim":
        return asal, "المقدرة على ما قبل ياء المتكلم منع من ظهورها اشتغال المحل بالحركة المناسبة"
    return asal, zhahir


def subj_suffix(a: dict) -> str:
    """Ambil kode subjek dari bw, misalnya '3MP', '1S', 'D'. Kosong jika tidak ada."""
    for s in a.get("bw", "").split("+"):
        if "_SUBJ:" in s:
            kode = s.split("_SUBJ:")[1]
            return kode.split("_")[0]
    return ""


def fail_bariz(a: dict) -> tuple[str, str] | None:
    """Fa'il berupa dhamir muttashil yang tampak: (nama Arab, harakat bina'). None jika tidak ada."""
    asp = a.get("asp")
    kode = subj_suffix(a)
    if asp == "p":
        peta = {
            "1S": ("تاء المتكلم", "dhamm"), "2MS": ("تاء المخاطب", "fath"), "2FS": ("تاء المخاطبة", "kasr"),
            "1P": ("نا", "sukun"), "3MP": ("واو الجماعة", "sukun"), "3MD": ("ألف الاثنين", "sukun"),
            "3FD": ("ألف الاثنين", "sukun"), "3FP": ("نون النسوة", "fath"), "2MP": ("التاء", "dhamm"),
            "2FP": ("التاء", "dhamm"), "2D": ("التاء", "dhamm"),
        }
        return peta.get(kode)
    if asp in ("i", "c"):
        if kode in ("3MP", "2MP", "MP"):
            return ("واو الجماعة", "sukun")
        if kode in ("D", "3D", "2D", "3MD", "3FD"):
            return ("ألف الاثنين", "sukun")
        if kode in ("2FS", "FS"):
            return ("ياء المخاطبة", "sukun")
        if kode in ("3FP", "2FP", "FP"):
            return ("نون النسوة", "fath")
    return None


def afal_khamsah(a: dict) -> bool:
    return a.get("asp") == "i" and subj_suffix(a) in ("3MP", "2MP", "MP", "D", "3D", "2D", "3MD", "3FD", "2FS", "FS")


def nun_niswah(a: dict) -> bool:
    return subj_suffix(a) in ("3FP", "2FP", "FP")


def mutal_akhir(teks_gundul_inti: str) -> str | None:
    if teks_gundul_inti.endswith(("ا", "ى")):
        return "alif"
    if teks_gundul_inti.endswith("و"):
        return "wawu"
    if teks_gundul_inti.endswith("ي"):
        return "ya"
    return None


def tanda_mudhari(a: dict, kasus: str, inti_gundul: str) -> tuple[str, str] | tuple[None, str]:
    if nun_niswah(a):
        return None, "مبني على السكون لاتصاله بنون النسوة"
    if afal_khamsah(a):
        if kasus == "raf":
            return "ثبوت النون", "لأنه من الأفعال الخمسة"
        return "حذف النون", "لأنه من الأفعال الخمسة"
    m = mutal_akhir(inti_gundul)
    if kasus == "raf":
        if m == "alif":
            return "الضمة", "المقدرة على الألف منع من ظهورها التعذر"
        if m in ("wawu", "ya"):
            return "الضمة", "المقدرة على " + ("الواو" if m == "wawu" else "الياء") + " منع من ظهورها الثقل"
        return "الضمة", "الظاهرة على آخره"
    if kasus == "nashb":
        if m == "alif":
            return "الفتحة", "المقدرة على الألف منع من ظهورها التعذر"
        return "الفتحة", "الظاهرة على آخره"
    if m:
        return "حذف حرف العلة", "من آخره"
    return "السكون", "الظاهر على آخره"


def bina_madhi(a: dict, inti_gundul: str) -> str:
    kode = subj_suffix(a)
    if kode == "3MP":
        return "مبني على الضم لاتصاله بواو الجماعة"
    if kode in ("1S", "2MS", "2FS", "1P", "3FP", "2MP", "2FP", "2D"):
        return "مبني على السكون لاتصاله بضمير رفع متحرك"
    if inti_gundul.endswith(("ا", "ى")) and kode in ("3MS", ""):
        return "مبني على الفتح المقدر على الألف منع من ظهوره التعذر"
    return "مبني على الفتح"


def bina_amr(a: dict, inti_gundul: str) -> str:
    if nun_niswah(a):
        return "مبني على السكون لاتصاله بنون النسوة"
    if fail_bariz(a):
        return "مبني على حذف النون"
    if mutal_akhir(inti_gundul) and len(inti_gundul) <= 2:
        return "مبني على حذف حرف العلة"
    return "مبني على السكون"


# bina' dhamir muttashil sebagai enklitik (kode enc0 CAMeL)
BINA_ENKLITIK = {
    "3ms": ("الهاء", "dhamm"), "3fs": ("ها", "sukun"), "3mp": ("هم", "sukun"), "3fp": ("هنّ", "fath"),
    "3d": ("هما", "sukun"), "2ms": ("الكاف", "fath"), "2fs": ("الكاف", "kasr"), "2mp": ("كم", "sukun"),
    "2fp": ("كنّ", "fath"), "2d": ("كما", "sukun"), "1s": ("ياء المتكلم", "sukun"), "1p": ("نا", "sukun"),
}


def info_enklitik(enc0: str) -> tuple[str, str]:
    kode = enc0.split("_")[0]
    return BINA_ENKLITIK.get(kode, ("الضمير", "sukun"))


NAMA_LATIN = {
    "إنّ": "inna", "أنّ": "anna", "كأنّ": "ka'anna", "لكنّ": "lakinna", "ليت": "laita", "لعلّ": "la'alla",
    "كان": "kana", "أصبح": "ashbaha", "أضحى": "adhha", "أمسى": "amsa", "ظلّ": "zhalla", "بات": "bata",
    "صار": "shara", "ليس": "laisa", "ما زال": "ma zala", "ما دام": "ma dama",
    "في": "fi", "من": "min", "إلى": "ila", "عن": "'an", "على": "'ala", "رب": "rubba", "حتى": "hatta",
    "الباء": "ba'", "اللام": "lam", "الكاف": "kaf", "واو القسم": "wawu qasam", "تاء القسم": "ta' qasam",
    "لن": "lan", "لم": "lam", "لمّا": "lamma", "أنْ": "an", "كي": "kai", "إذن": "idzan",
    "لا الناهية": "la nahiyah", "لام الأمر": "lam amr",
    "واو الجماعة": "wawu jama'ah", "ألف الاثنين": "alif itsnain", "ياء المخاطبة": "ya' mukhathabah",
    "نون النسوة": "nun niswah", "تاء المتكلم": "ta' mutakallim", "تاء المخاطب": "ta' mukhathab",
    "تاء المخاطبة": "ta' mukhathabah", "التاء": "ta'", "نا": "na", "الهاء": "ha'", "ها": "ha", "هم": "hum",
    "هنّ": "hunna", "هما": "huma", "الكاف": "kaf", "كم": "kum", "كنّ": "kunna", "كما": "kuma",
    "ياء المتكلم": "ya' mutakallim",
}


def latin(nama: str | None) -> str:
    if not nama:
        return ""
    return NAMA_LATIN.get(nama, nama)
