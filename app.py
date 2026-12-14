import streamlit as st
from config import REQUEST_TIMEOUT
from database.db import init_db, get_cached_analysis, save_analysis_result, load_table_df
from analysis.cleaner import clean_text, make_input_hash
from analysis.detector import analyze_claim_and_refs
from analysis.explainer import generate_summary_and_eli5

st.set_page_config(page_title="Cek Klaim & Edukasi ELI5", layout="wide")
init_db()

st.title("Asisten Cek Klaim & Penjelasan Ramah (ELI5)")
st.caption("Membantu memahami informasi, rujukan pembanding, dan gaya bahasa secara tenang dan mudah dipahami.")

tab_cek, tab_data, tab_riwayat = st.tabs([
    "Cek Klaim / Berita",
    "Data Rujukan & Scraping",
    "Riwayat & Evaluasi",
])

with tab_cek:
    user_input = st.text_area(
        "Tempelkan pesan berantai, klaim, atau potongan berita di sini:",
        height=140,
        placeholder="Contoh: Pesan yang mengklaim suatu bahan alami bisa menyembuhkan penyakit berat dalam 2 hari...",
    )

    if st.button("Periksa Sekarang", type="primary"):
        cleaned = clean_text(user_input)
        if not cleaned:
            st.warning("Silakan masukkan teks klaim atau berita terlebih dahulu.")
        else:
            input_hash = make_input_hash(cleaned)
            cached = get_cached_analysis(input_hash)

            if cached:
                st.info("Hasil dimuat dari cache lokal agar lebih cepat.")
                result = cached
            else:
                with st.spinner("Mencocokkan rujukan dan menyusun penjelasan ramah..."):
                    det = analyze_claim_and_refs(cleaned)
                    exp = generate_summary_and_eli5(
                        claim_text=cleaned,
                        status_indication=det["status_indication"],
                        bias_indicator=det["bias_indicator"],
                        matched_refs=det["matched_refs"],
                    )
                    result = {
                        "article_id": None,
                        "input_hash": input_hash,
                        "input_text": cleaned,
                        "status_indication": det["status_indication"],
                        "bias_indicator": det["bias_indicator"],
                        "summary_text": exp["summary_text"],
                        "eli5_text": exp["eli5_text"],
                        "matched_refs": det["matched_refs"],
                    }
                    save_analysis_result(result)

            col1, col2 = st.columns(2)
            col1.metric("Indikasi Awal", result["status_indication"])
            col2.metric("Indikator Gaya Bahasa", result["bias_indicator"])

            st.subheader("Penjelasan Ramah (ELI5)")
            st.write(result["eli5_text"])

            st.subheader("Ringkasan Singkat")
            st.write(result["summary_text"])

            with st.expander("Rujukan Pembanding & Catatan Keterbatasan"):
                if result["matched_refs"]:
                    for ref in result["matched_refs"]:
                        st.markdown(f"- **{ref.get('source_name', 'Rujukan')}**: {ref.get('claim_text', '')}")
                else:
                    st.write("Belum ada rujukan yang cocok kuat di basis data saat ini; disarankan memeriksa kanal resmi terkait.")
                st.caption("Catatan: Hasil ini merupakan alat bantu pemahaman awal, bukan keputusan mutlak.")

with tab_data:
    st.subheader("Arsip Rujukan (`fact_checks`)")
    st.dataframe(load_table_df("fact_checks", limit=50), use_container_width=True)

    st.subheader("Artikel Tersimpan (`articles`)")
    st.dataframe(load_table_df("articles", limit=50), use_container_width=True)

with tab_riwayat:
    st.subheader("Riwayat Pengecekan (`analysis_results`)")
    st.dataframe(load_table_df("analysis_results", limit=50), use_container_width=True)
