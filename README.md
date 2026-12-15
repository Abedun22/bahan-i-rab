# Bahan riset tools i'rab bahasa Arab (teks bebas)

Dikumpulkan 15 Desember 2026. Folder ini berisi data, alat, dan daftar rujukan untuk membangun tools i'rab yang bisa membaca teks Arab apa saja, bukan hanya Al-Qur'an.

## Ringkasan

- Belum ada dataset terbuka yang berisi kalimat i'rab lengkap untuk teks bebas. Dataset i'rab terbaik yang tersedia masih berbasis Al-Qur'an.
- Karena itu, rancangan yang paling masuk akal punya tiga lapis. Lapis pertama membaca harakat dan morfologi (CAMeL Tools). Lapis kedua menentukan kedudukan kata (nahwu). Lapis ketiga menyusun kalimat i'rab dari aturan kitab.
- Lapis nahwu bisa dilatih dari treebank Al-Qur'an (sekitar 135 ribu token berlabel i'rab) ditambah treebank bahasa Arab modern (UD Arabic-PADT).
- Data acuan dari pengajar tetap wajib ada. Kalau tidak ada, kita tidak bisa mengukur apakah hasil tools-nya benar.

## Isi folder

| Folder | Isi | Lisensi | Kegunaan |
|---|---|---|---|
| `data/Quranic/` | Quranic Treebank (NoorBayan): 77 ribu kata Al-Qur'an dengan jenis kata, kasus, akar, lemma, label i'rab, dan relasi antarkata | MIT (diturunkan dari Quranic Arabic Corpus yang GPL) | data latih dan uji lapis nahwu |
| `data/olahan/quran_irab.jsonl` | hasil olahan treebank di atas: satu baris per token, label sudah dinormalkan | ikut sumber | siap dipakai |
| `data/olahan/statistik_label.tsv` | jumlah token per label i'rab (54 label) | | melihat label mana yang datanya sedikit |
| `data/UD_Arabic-PADT/` | treebank bahasa Arab modern (berita), format CoNLL-U, sekitar 280 ribu token | CC BY-NC-SA 3.0, tidak boleh untuk komersial | lapis nahwu untuk teks non-Qur'an |
| `data/Tashkeela/` | 75 juta kata berharakat lengkap, 97 kitab klasik dan modern (1,1 GB) | GPL v2 | melatih pemberian harakat untuk teks gundul |
| `data/arabic-text-diacritization/` | Tashkeela yang sudah dibersihkan dan dibagi latih/validasi/uji | MIT | tolok ukur pemberian harakat |
| `scripts/ekstrak_treebank_quran.py` | mengubah treebank jadi JSONL | | |
| `scripts/analisis_morfologi.py` | analisis harakat, jenis kata, dan kasus untuk teks bebas | | lapis morfologi |
| `referensi/glosarium_label_irab.tsv` | 54 label treebank beserta istilah pesantren dan hukum asalnya | | menyusun kalimat i'rab dalam bahasa Indonesia |
| `referensi/template_data_acuan.tsv` | format isian contoh i'rab dari pengajar | | data acuan untuk menguji tools |

Repo ini hanya menyimpan hasil olahan, skrip, dan rujukan. Data mentah (sekitar 1,3 GB) tidak disimpan di sini. Untuk menyiapkannya:

1. Unduh data mentah: `bash scripts/unduh_data.sh`.
2. Pasang CAMeL Tools: `pip install -r requirements.txt`, lalu `camel_data -i light`.
3. Buka hasil olahan: `gunzip -k data/olahan/quran_irab.jsonl.gz`, atau buat ulang dengan `python3 scripts/ekstrak_treebank_quran.py`.

## Hasil uji morfologi pada teks gundul

Kalimat uji: `إن العلم نور يهدي صاحبه إلى طريق الخير`

| Kata | Hasil CAMeL | Seharusnya |
|---|---|---|
| إن | dianggap singkatan | huruf taukid dan nashab |
| العلم | majrur | isim inna, manshub |
| صاحبه | marfu' | maf'ul bih, manshub |
| طريق, الخير | majrur | benar |

Artinya, morfologi saja tidak cukup. Harakat akhir kata baru bisa benar setelah lapis nahwu tahu kedudukan kata. Karena itu, kedua lapis ini harus bekerja bersama, bukan berurutan satu arah.

## Kitab rujukan di Maktabah Syamilah

Semua kitab ini bisa aku baca dan kutip langsung lewat koneksi Syamilah di sesi ini. Angka dalam kurung adalah id kitab di Syamilah.

Kaidah nahwu (untuk menyusun aturan dan teks penjelasan):

- Al-Ajurumiyah, Ibnu Ajurum (11371), beserta Hasyiah Ibnu Qasim (7368) dan Mutammimah al-Ajurumiyah (4234).
- Syarh Qathr an-Nada, Ibnu Hisyam (6970).
- Syarh Ibnu 'Aqil 'ala Alfiyah Ibnu Malik (9904).
- Jami' ad-Durus al-'Arabiyyah, al-Ghalayaini (3284).
- An-Nahwu al-Wafi, 'Abbas Hasan (10641).
- Mughni al-Labib, Ibnu Hisyam (6972). Ini rujukan utama untuk i'rab huruf dan kedudukan jumlah.

Contoh i'rab Al-Qur'an (untuk data acuan dan template kalimat):

- Al-Jadwal fi I'rab al-Qur'an, Mahmud Shafi (22916). Ringkas, mengi'rab kata yang perlu saja, ditambah kedudukan setiap jumlah.
- I'rab al-Qur'an li ad-Da'as (23584). Mengi'rab hampir setiap kata dengan gaya pendek dan seragam. Formatnya paling mudah diubah jadi data.
- I'rab al-Qur'an wa Bayanuhu, Muhyiddin Darwisy (2163).
- At-Tibyan, al-'Ukbari (22928), dan I'rab al-Qur'an, an-Nahhas (23587). Kitab klasik untuk melihat beberapa wajh i'rab.

Contoh i'rab di luar Al-Qur'an (penting untuk teks bebas):

- I'rab ma Yusykil min Alfazh al-Hadits, al-'Ukbari (7001): hadis.
- 'Uqud az-Zabarjad, as-Suyuthi (23077): i'rab hadis Musnad Ahmad.
- Al-'Uddah fi I'rab al-'Umdah, Ibnu Farhun (150600): hadis 'Umdat al-Ahkam.
- Fath al-Kabir al-Muta'al fi I'rab al-Mu'allaqat, ad-Durrah (151017): syair Mu'allaqat.
- I'rab Lamiyyat asy-Syanfara, al-'Ukbari (6998), dan Al-'Umdah fi I'rab al-Burdah (23652): syair.
- I'rab La Ilaha Illallah, Hasan Musa asy-Syair (8697).

Catatan: kitab-kitab ini kadang berbeda wajh. Pada surat Al-'Ashr, misalnya, Al-Jadwal membaca huruf lam pada لَفِي sebagai lam qasam, sedangkan I'rab ad-Da'as membacanya lam muzahlaqah. Tools yang baik sebaiknya bisa menyimpan lebih dari satu wajh.

## Yang sudah aku periksa dan aku buang

- Repo "turath-*-i3rab-dependency-parse" di GitHub (ElNeMeR70) mengaku sebagai parser i'rab. Setelah kodenya dibaca, outputnya ternyata ditulis mati untuk satu kalimat contoh. Repo ini tidak bisa dipakai.
- Mirror Quranic Arabic Corpus dalam format Text-Fabric (q-ran/quran) isinya sama dengan treebank NoorBayan, jadi tidak aku simpan.

## Yang belum bisa diambil dari sesi ini

- Penn Arabic Treebank (LDC): berbayar.
- Dataset di Hugging Face, misalnya Gazelle yang berisi sekitar 1.090 instruksi i'rab kalimat: jaringan sesi ini tidak mengizinkan huggingface.co.
- I3rab Dependency Treebank (korpus bahasa Arab modern dari Yordania): baru ada makalahnya, filenya belum ditemukan.
- File asli Quranic Arabic Corpus: unduhannya meminta email, dan isinya sudah tercakup di treebank NoorBayan.

## Langkah berikutnya yang aku sarankan

1. Kumpulkan 200 sampai 300 contoh i'rab teks bebas dari pengajar memakai `referensi/template_data_acuan.tsv`. Campurkan matan kitab, hadis, dan kalimat sehari-hari.
2. Tentukan satu gaya kalimat i'rab sebagai standar, misalnya gaya ad-Da'as untuk versi ringkas dan gaya Al-Ajurumiyah untuk versi lengkap.
3. Susun aturan tanda i'rab (zhahirah, muqaddarah, mahalli, mabni) dari Al-Ajurumiyah dan Qathr an-Nada.
4. Buat purwarupa: CAMeL Tools untuk morfologi, model nahwu yang dilatih dari treebank, lalu aturan dan Claude untuk menyusun kalimat i'rab beserta penjelasannya.
5. Uji purwarupa itu dengan data acuan dari langkah pertama.

## Sumber

- Quranic Treebank: https://github.com/NoorBayan/Quranic (makalah data: DOI 10.1016/j.dib.2025.111940)
- Quranic Arabic Corpus: https://corpus.quran.com
- UD Arabic-PADT: https://github.com/UniversalDependencies/UD_Arabic-PADT
- Tashkeela: https://sourceforge.net/projects/tashkeela/
- Tashkeela bersih: https://github.com/AliOsm/arabic-text-diacritization
- CAMeL Tools: https://github.com/CAMeL-Lab/camel_tools
- Makalah I3rab Dependency Treebank: https://www.researchgate.net/publication/351755028_Syntactic_Annotation_in_the_I3rab_Dependency_Treebank
- Gazelle: https://arxiv.org/pdf/2410.18163

## Purwarupa tools i'rab (`irab/`)

Purwarupa ini mengi'rab kalimat tingkat Al-Ajurumiyah, baik teks gundul maupun berharakat. Hasilnya berupa kalimat i'rab berbahasa Arab dan Indonesia.

Cara pakai:

```bash
pip install -r requirements.txt && camel_data -i light
python -m irab "إن العلم نور يهدي صاحبه"
python tests/uji.py kalimat_uji_buta.tsv
```

Cara kerjanya:

1. Morfologi (`morfologi.py`): CAMeL Tools memberi semua kemungkinan analisis. Kandidat disaring berdasarkan ejaan hamzah dan harakat yang ditulis pengguna.
2. Nahwu (`nahwu.py`): aturan 'amil dari kanan ke kiri, yaitu jar, inna, kana, nawashib, jawazim, fi'il-fa'il-maf'ul, mubtada'-khabar, na'at, idhafah, 'athaf, badal, hal, zharaf, dan shilah.
3. Tanda i'rab (`alamat.py`): tanda asli dan pengganti, muqaddarah, mamnu' min sharf, af'al khamsah, dan bina'.
4. Penyusun (`pipeline.py`): kalimat i'rab, harakat akhir hasil, dan peringatan jika harakat input tidak cocok.

Hasil uji (kedudukan kata):

| Set | Isi | Hasil pertama | Setelah perbaikan |
|---|---|---|---|
| `kalimat_uji.tsv` | 37 kalimat, dipakai untuk menyetel | 29/37 | 36/37 |
| `kalimat_uji_tertutup.tsv` | 26 kalimat baru | 20/26 (89% unit) | 26/26 |
| `kalimat_uji_buta.tsv` | 22 kalimat baru, ditulis sebelum dijalankan | 15/22 (89% unit) | 22/22 |

Angka yang jujur untuk kalimat baru adalah hasil pertama, sekitar 89% unit benar. Kolom "setelah perbaikan" sudah ikut disetel.

Batasan yang diketahui:

- Teks gundul yang memang ambigu tidak bisa diputuskan tanpa harakat. Contohnya "أكرمت" (akramtu atau akramat) dan "الواجب" (na'at atau maf'ul bih).
- Belum ditangani: istitsna', munada lengkap, jumlah syarat, ism tafdhil, khabar lebih dari satu, kalimat panjang berlapis, dan pilihan wajh i'rab lebih dari satu.
- CAMeL tidak menulis syaddah pada lam syamsiyah (الطالِب, bukan الطّالِب).
