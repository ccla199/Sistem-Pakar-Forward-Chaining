
import streamlit as st
import pandas as pd
import re

st.set_page_config(
    page_title="Sistem Pakar Kemandirian Anak ASD",
    page_icon="🧩",
    layout="wide"
)


# =====================================
# MEMUAT CSS
# =====================================

def load_css(file_name):
    with open(file_name, encoding="utf-8") as f:
        st.markdown(
            f"<style>{f.read()}</style>",
            unsafe_allow_html=True
        )

load_css("style.css")

# =====================================
# 1. MEMUAT DATA EXCEL
# =====================================

@st.cache_data
def load_data():

    data_gejala = pd.read_excel(
        "Data_Gejala.xlsx", header=1
    )

    aturan_eating = pd.read_excel(
        "Basis_Aturan_Eating.xlsx", header=1
    )

    aturan_drinking = pd.read_excel(
        "Basis_Aturan_Drinking.xlsx", header=1
    )

    aturan_brushing = pd.read_excel(
        "Basis_Aturan_Brushing_Teeth.xlsx", header=1
    )

    aturan_dressing = pd.read_excel(
        "Basis_Aturan_Dressing.xlsx", header=1
    )

    aturan_taking_off = pd.read_excel(
        "Basis_Aturan_Taking_Off_Clothes.xlsx", header=1
    )

    daftar_data = [
        data_gejala,
        aturan_eating,
        aturan_drinking,
        aturan_brushing,
        aturan_dressing,
        aturan_taking_off
    ]

    for i, data in enumerate(daftar_data):

        data = data.loc[
            :,
            ~data.columns.astype(str).str.startswith("Unnamed")
        ]

        data = data.dropna(axis=1, how="all")

        daftar_data[i] = data

    return daftar_data


try:
    (
        data_gejala,
        aturan_eating,
        aturan_drinking,
        aturan_brushing,
        aturan_dressing,
        aturan_taking_off
    ) = load_data()

except Exception as e:
    st.error("Gagal membaca file Excel.")
    st.write(e)
    st.stop()


# =====================================
# 2. DAFTAR ATURAN AKTIVITAS
# =====================================

aturan_aktivitas = {
    "Eating": aturan_eating,
    "Drinking": aturan_drinking,
    "Brushing Teeth": aturan_brushing,
    "Dressing": aturan_dressing,
    "Taking Off Clothes": aturan_taking_off
}

prefix_aktivitas = {
    "Eating": "A",
    "Drinking": "B",
    "Brushing Teeth": "C",
    "Dressing": "D",
    "Taking Off Clothes": "E"
}


# =====================================
# 3. MENGAMBIL DATA TAHAPAN
#    DARI DATA GEJALA
# =====================================

def ambil_tahapan(nama_aktivitas):

    prefix = prefix_aktivitas[nama_aktivitas]

    kolom_kode = None

    for kolom in data_gejala.columns:

        nilai = (
            data_gejala[kolom]
            .astype(str)
            .str.strip()
        )

        cocok = nilai.str.fullmatch(
            prefix + r"\d+",
            case=False
        )

        if cocok.any():
            kolom_kode = kolom
            break

    if kolom_kode is None:
        raise ValueError(
            "Kolom kode tahapan tidak ditemukan pada Data_Gejala.xlsx."
        )

    kolom_nama = None

    for kolom in data_gejala.columns:

        if kolom == kolom_kode:
            continue

        nilai = data_gejala[kolom].dropna().astype(str)

        if len(nilai) > 0:
            kolom_nama = kolom
            break

    hasil = []

    for _, baris in data_gejala.iterrows():

        kode = str(baris[kolom_kode]).strip()

        if re.fullmatch(prefix + r"\d+", kode, re.IGNORECASE):

            if kolom_nama is not None:
                nama = str(baris[kolom_nama]).strip()
            else:
                nama = kode

            hasil.append({
                "kode": kode,
                "nama": nama
            })

    hasil.sort(key=lambda x: int(re.search(r"\d+", x["kode"]).group()))

    return hasil


# =====================================
# 4. FORWARD CHAINING
# =====================================

def forward_chaining(fakta_awal, basis_aturan):

    fakta = set(fakta_awal)
    aturan_terpakai = []
    kesimpulan_baru = []

    perubahan = True

    while perubahan:

        perubahan = False

        for _, aturan in basis_aturan.iterrows():

            kode = str(aturan["Kode Aturan"]).strip()
            kondisi = str(aturan["Kondisi (IF)"])
            kesimpulan = str(aturan["Kesimpulan (THEN)"])

            daftar_kondisi = [
                item.replace(" = TRUE", "").strip()
                for item in kondisi.split(" AND ")
            ]

            hasil = (
                kesimpulan
                .replace(" = TRUE", "")
                .replace("*", "")
                .strip()
            )

            if all(item in fakta for item in daftar_kondisi):

                if hasil not in fakta:

                    fakta.add(hasil)
                    kesimpulan_baru.append(hasil)
                    aturan_terpakai.append(kode)

                    perubahan = True

    return fakta, aturan_terpakai, kesimpulan_baru


# =====================================
# 5. MENGHITUNG PERSENTASE PROMPT
# =====================================

def hitung_persentase_prompt(jawaban):

    total = len(jawaban)

    if total == 0:
        raise ValueError("Jawaban prompt belum diisi.")

    physical = jawaban.count("Physical") / total * 100
    gestural = jawaban.count("Gestural") / total * 100
    verbal = jawaban.count("Verbal") / total * 100

    return physical, gestural, verbal


# =====================================
# 6. KLASIFIKASI BERDASARKAN TABEL 4
# =====================================

def klasifikasi_kemandirian(physical, gestural, verbal):

    hasil = []

    if physical > 70:
        hasil.append("TO1")

    if gestural >= 70 or (
        physical <= 70 and verbal <= 70
    ):
        hasil.append("TO2")

    if verbal > 70:
        hasil.append("TO3")

    return hasil


# =====================================
# 7. TAMPILAN APLIKASI
# =====================================

st.title("Sistem Pakar Kemandirian Anak ASD")

st.write(
    "Sistem pakar untuk mengklasifikasikan tingkat "
    "kemandirian anak ASD berdasarkan aktivitas sehari-hari "
    "menggunakan metode Forward Chaining."
)

st.divider()

st.subheader("Input Aktivitas")

nama_aktivitas = st.selectbox(
    "Pilih aktivitas:",
    list(aturan_aktivitas.keys())
)

try:
    tahapan = ambil_tahapan(nama_aktivitas)

except Exception as e:
    st.error(str(e))
    st.stop()

st.write("Isi kondisi dan jenis bantuan untuk setiap tahapan.")

fakta_awal = []
jawaban_prompt = []

for i, item in enumerate(tahapan):

    st.markdown(f"**{item['kode']} - {item['nama']}**")

    kolom1, kolom2 = st.columns(2)

    with kolom1:

        selesai = st.checkbox(
            "Tahapan dilakukan",
            key=f"selesai_{nama_aktivitas}_{item['kode']}"
        )

        if selesai:
            fakta_awal.append(item["kode"])

    with kolom2:

        prompt = st.selectbox(
            "Jenis bantuan",
            [
                "Pilih jenis bantuan",
                "Physical",
                "Gestural",
                "Verbal"
            ],
            key=f"prompt_{nama_aktivitas}_{item['kode']}"
        )

        if prompt != "Pilih jenis bantuan":
            jawaban_prompt.append(prompt)

    st.divider()


# =====================================
# 8. PROSES SISTEM PAKAR
# =====================================

if st.button("Proses Klasifikasi", type="primary"):

    if len(jawaban_prompt) != len(tahapan):

        st.warning(
            "Lengkapi pilihan jenis bantuan pada seluruh tahapan."
        )

    else:

        aturan = aturan_aktivitas[nama_aktivitas]

        hasil_fakta, aturan_digunakan, kesimpulan = (
            forward_chaining(fakta_awal, aturan)
        )

        physical, gestural, verbal = (
            hitung_persentase_prompt(jawaban_prompt)
        )

        st.divider()
        st.header("Hasil Pemeriksaan")

        st.subheader("1. Hasil Forward Chaining")

        st.write("Aktivitas:", nama_aktivitas)

        st.write(
            "Aturan yang dijalankan:",
            aturan_digunakan
        )

        st.write(
            "Kesimpulan baru:",
            kesimpulan
        )

        if "Displaying Classification Result" in hasil_fakta:

            st.success("Aktivitas mencapai tahap klasifikasi.")

            st.subheader("2. Persentase Jenis Bantuan")

            hasil_persentase = pd.DataFrame({
                "Jenis Bantuan": [
                    "Physical",
                    "Gestural",
                    "Verbal"
                ],
                "Persentase": [
                    physical,
                    gestural,
                    verbal
                ]
            })

            hasil_persentase["Persentase"] = (
                hasil_persentase["Persentase"].round(2)
            )

            st.dataframe(
                hasil_persentase,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("3. Hasil Klasifikasi")

            hasil_klasifikasi = klasifikasi_kemandirian(
                physical,
                gestural,
                verbal
            )

            if hasil_klasifikasi:

                for hasil in hasil_klasifikasi:
                    st.success(
                        f"Hasil klasifikasi: {hasil}"
                    )

            else:
                st.info(
                    "Tidak ada kategori yang terpenuhi "
                    "berdasarkan kondisi klasifikasi pada jurnal."
                )

        else:

            st.warning(
                "Aktivitas belum mencapai tahap "
                "Displaying Classification Result "
                "berdasarkan aturan pada file Excel."
            )

        st.caption(
            "Klasifikasi mengikuti ketentuan pada Tabel 4 jurnal. "
            "Jika lebih dari satu kategori terpenuhi, "
            "semua kategori yang terpenuhi ditampilkan."
        )
