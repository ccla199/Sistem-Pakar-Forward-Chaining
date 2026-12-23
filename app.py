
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
    kode_aktivitas = {
        "Eating": "NO1",
        "Drinking": "NO2",
        "Brushing Teeth": "NO3",
        "Dressing": "NO4",
        "Taking Off Clothes": "NO5"
    }

    kode = kode_aktivitas[nama_aktivitas]

    tahapan = data_gejala[
        data_gejala["Kode Aktivitas"] == kode
    ]

    hasil = []

    for _, baris in tahapan.iterrows():
        hasil.append({
            "kode": baris["Kode Tahapan"],
            "nama": baris["Nama Tahapan Aktivitas"]
        })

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
    "Klasifikasi tingkat kemandirian anak ASD "
    "berdasarkan aktivitas sehari-hari menggunakan "
    "metode Forward Chaining."
)

st.divider()

st.subheader("Kuesioner Aktivitas")

nama_aktivitas = st.selectbox(
    "Pilih aktivitas:",
    list(aturan_aktivitas.keys())
)

tahapan = ambil_tahapan(nama_aktivitas)

st.write(
    "Pilih jenis bantuan yang dibutuhkan pada setiap tahapan."
)

jawaban_prompt = []

for i, item in enumerate(tahapan):

    st.markdown(
        f"**{i + 1}. {item['nama']}**"
    )

    prompt = st.radio(
        "Jenis bantuan:",
        [
            "Tidak diisi",
            "Physical",
            "Gestural",
            "Verbal"
        ],
        index=0,
        horizontal=True,
        key=f"prompt_{nama_aktivitas}_{item['kode']}"
    )

    jawaban_prompt.append(prompt)

    st.divider()


# =====================================
# 8. PROSES SISTEM PAKAR
# =====================================

if st.button("Lihat Hasil Klasifikasi", type="primary"):

    # Mengubah jawaban kosong menjadi nilai 0
    jawaban_valid = [
        x for x in jawaban_prompt
        if x != "Tidak diisi"
    ]

    total_tahapan = len(tahapan)

    physical = (
        jawaban_valid.count("Physical")
        / total_tahapan * 100
    )

    gestural = (
        jawaban_valid.count("Gestural")
        / total_tahapan * 100
    )

    verbal = (
        jawaban_valid.count("Verbal")
        / total_tahapan * 100
    )

    # Fakta Forward Chaining berasal dari tahapan
    # yang memiliki jawaban jenis bantuan
    fakta_awal = [
        item["kode"]
        for item, jawaban in zip(tahapan, jawaban_prompt)
        if jawaban != "Tidak diisi"
    ]

    aturan = aturan_aktivitas[nama_aktivitas]

    hasil_fakta, aturan_digunakan, kesimpulan = (
        forward_chaining(fakta_awal, aturan)
    )

    st.divider()
    st.header("Hasil Pemeriksaan")

    st.subheader("1. Persentase Jenis Bantuan")

    hasil_persentase = pd.DataFrame({
        "Jenis Bantuan": [
            "Physical",
            "Gestural",
            "Verbal"
        ],
        "Persentase": [
            round(physical, 2),
            round(gestural, 2),
            round(verbal, 2)
        ]
    })

    st.dataframe(
        hasil_persentase,
        use_container_width=True,
        hide_index=True
    )

    st.write(
        "Total tahapan:", total_tahapan
    )

    st.write(
        "Tahapan tidak diisi:",
        jawaban_prompt.count("Tidak diisi")
    )

    st.subheader("2. Hasil Forward Chaining")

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
                "Tidak ada kategori yang terpenuhi."
            )

    else:

        st.warning(
            "Aktivitas belum mencapai tahap "
            "Displaying Classification Result "
            "berdasarkan aturan pada file Excel."
        )

    st.caption(
        "Hasil klasifikasi mengikuti ketentuan Tabel 4 jurnal."
    )


# =====================================
# 8. PROSES SISTEM PAKAR
# =====================================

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
