#!/usr/bin/env bash
# Unduh ulang semua data mentah yang tidak disimpan di repo ini.
# Pakai: bash scripts/unduh_data.sh   (dari folder utama repo)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data && cd data

git clone --depth 1 https://github.com/NoorBayan/Quranic.git
git clone --depth 1 https://github.com/UniversalDependencies/UD_Arabic-PADT.git
git clone --depth 1 https://github.com/AliOsm/arabic-text-diacritization.git

# Tashkeela (1,1 GB setelah dibuka)
mkdir -p Tashkeela
curl -L -o Tashkeela/tashkeela.zip https://sourceforge.net/projects/tashkeela/files/latest/download
(cd Tashkeela && unzip -q tashkeela.zip && rm tashkeela.zip)

# Buka arsip treebank Al-Qur'an (butuh unar: apt-get install unar)
cd Quranic/corpus
unar -q -o extracted Quranic.rar
iconv -f UTF-16 -t UTF-8 extracted/Quranic.csv > extracted/Quranic.utf8.tsv
for f in RelLabels pos; do iconv -f UTF-16 -t UTF-8 $f.csv > $f.utf8.tsv; done
echo "Selesai. Jalankan: python3 scripts/ekstrak_treebank_quran.py"
