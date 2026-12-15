"""Pakai:  python -m irab "إن العلم نور"      (tambahkan --json untuk keluaran JSON)"""
import argparse
import json
import sys

from .pipeline import irab_kalimat, kalimat_berharakat, ke_dict


def main():
    p = argparse.ArgumentParser(description="Purwarupa pengi'rab bahasa Arab")
    p.add_argument("teks", nargs="*", help="teks Arab; kosongkan untuk membaca dari stdin")
    p.add_argument("--json", action="store_true")
    p.add_argument("--bahasa", choices=["ar", "id", "keduanya"], default="keduanya")
    arg = p.parse_args()
    teks = " ".join(arg.teks) or sys.stdin.read()
    hasil = irab_kalimat(teks)
    if arg.json:
        print(json.dumps(ke_dict(hasil), ensure_ascii=False, indent=2))
        return
    for kalimat in hasil:
        print("=" * 60)
        print(kalimat_berharakat(kalimat))
        print("-" * 60)
        for h in kalimat:
            if arg.bahasa in ("ar", "keduanya"):
                print(f"({h.teks}) {h.irab_ar}")
            if arg.bahasa in ("id", "keduanya"):
                print(f"    {h.irab_id}")
            if h.peringatan:
                print(f"    ⚠ {h.peringatan}")


if __name__ == "__main__":
    main()
