"""Ukur ketepatan peran per unit pada kalimat uji.  Pakai: python tests/uji.py [-v]"""
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irab import irab_kalimat  # noqa: E402

KELAS = {"huruf": "h", "fiil": "f"}


def ringkas(h, harap=""):
    if h.peran is None or h.peran == "kana":
        dasar = "f" if h.irab_ar.startswith("فعل") else "h"
    else:
        dasar = h.peran
    if ":" in harap:  # harapan menyertakan kasus, misalnya f:jazm
        return f"{dasar}:{h.kasus}"
    return dasar


def main():
    verbose = "-v" in sys.argv
    nama = next((x for x in sys.argv[1:] if x.endswith(".tsv")), "kalimat_uji.tsv")
    berkas = pathlib.Path(__file__).with_name(nama)
    baris = list(csv.DictReader(open(berkas, encoding="utf-8"), delimiter="\t"))
    benar_kal = benar_unit = total_unit = 0
    for b in baris:
        hasil = irab_kalimat(b["kalimat"])[0]
        harap = b["harapan"].split()
        dapat = [ringkas(h, harap[j] if j < len(harap) else "") for j, h in enumerate(hasil)]
        cocok = sum(x == y for x, y in zip(dapat, harap)) if len(dapat) == len(harap) else 0
        total_unit += len(harap)
        benar_unit += cocok
        ok = dapat == harap
        benar_kal += ok
        if not ok or verbose:
            print(("OK  " if ok else "SALAH ") + b["kalimat"] + f"  [{b['bab']}]")
            if not ok:
                print("   harap:", " ".join(harap))
                print("   dapat:", " ".join(dapat))
    print(f"\nKalimat benar penuh: {benar_kal}/{len(baris)}")
    print(f"Unit benar: {benar_unit}/{total_unit} ({100 * benar_unit / total_unit:.0f}%)")


if __name__ == "__main__":
    main()
