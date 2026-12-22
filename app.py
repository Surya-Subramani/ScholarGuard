import streamlit as st
from pathlib import Path
from preprocessing.parsers import extract_document
from preprocessing.chunker import create_chunks
from plagiarism.engine import PlagiarismEngine
from ai_detection.detector import AIDetector
from database.db import init_db, save_analysis, get_history
from reports.pdf_report import create_pdf_report

st.set_page_config(page_title="ScholarGuard", page_icon="🛡️", layout="wide")
init_db()

st.markdown("""
<style>
.block-container {padding-top:2rem}
.sg-title {font-size:42px;font-weight:800;color:#14213d}
.sg-sub {font-size:17px;color:#667085;margin-bottom:25px}
.flag {background:#fff4ed;border-left:5px solid #f79009;padding:14px;border-radius:8px;margin:8px 0}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="sg-title">🛡️ ScholarGuard</div>', unsafe_allow_html=True)
st.markdown('<div class="sg-sub">Academic Integrity Intelligence — semantic similarity, stylometric analysis and explainable screening.</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("ScholarGuard")
    page = st.radio("Navigation", ["Analyze Paper", "Reference Corpus", "Analysis History", "About"])
    st.divider()
    st.caption("Local-first final-year Data Science project")
    st.caption("AI-writing results are probabilistic signals, not proof.")

if page == "About":
    st.title("About ScholarGuard")
    st.write("""ScholarGuard analyzes academic documents for semantic similarity against a local reference corpus and statistical/stylometric signals associated with AI-generated writing. It is a decision-support tool: similarity does not by itself establish plagiarism, and AI-writing probability does not establish authorship.""")
    st.subheader("Technology Stack")
    st.write("Python • Streamlit • Sentence Transformers • FAISS • Scikit-learn • SQLite • Plotly • PyMuPDF • python-docx")
    st.stop()

if page == "Reference Corpus":
    st.title("Reference Corpus")
    st.write("Upload permitted research papers that ScholarGuard can use as a local comparison corpus.")
    uploads = st.file_uploader("Add reference papers", type=["pdf","docx"], accept_multiple_files=True)
    if uploads and st.button("Index Reference Papers", type="primary"):
        with st.spinner("Extracting and indexing reference papers..."):
            count = PlagiarismEngine().add_reference_documents(uploads)
        st.success(f"Indexed {count} reference chunks.")
    stats = PlagiarismEngine().stats()
    c1,c2 = st.columns(2)
    c1.metric("Reference documents", stats["documents"])
    c2.metric("Indexed chunks", stats["chunks"])
    st.info("ScholarGuard uses a local reference corpus. It does not pretend to search the entire internet.")
    st.stop()

if page == "Analysis History":
    st.title("Analysis History")
    rows = get_history()
    if not rows:
        st.info("No analyses yet.")
    else:
        import pandas as pd
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.stop()

st.title("Analyze Research Paper")
uploaded = st.file_uploader("Upload a PDF or DOCX research paper", type=["pdf","docx"])

if uploaded and st.button("🚀 Run ScholarGuard Analysis", type="primary", use_container_width=True):
    with st.spinner("Extracting document..."):
        document = extract_document(uploaded)
    if len(document["text"].split()) < 30:
        st.error("The document contains too little extractable text.")
        st.stop()

    with st.spinner("Creating semantic chunks..."):
        chunks = create_chunks(document)

    progress = st.progress(0, text="Running semantic similarity analysis...")
    sim_results = PlagiarismEngine().analyze(chunks)
    progress.progress(50, text="Running stylometric AI-writing analysis...")
    ai_results = AIDetector().analyze(chunks)
    progress.progress(85, text="Generating report...")

    similarities = [r["max_similarity"] for r in sim_results]
    flagged = [r for r in sim_results if r["max_similarity"] >= 0.72]
    similarity_score = min(100, sum(similarities)/max(1,len(similarities))*100)
    ai_score = min(100, sum(r["ai_probability"] for r in ai_results)/max(1,len(ai_results))*100)
    sources = len(set(r["source"] for r in flagged if r["source"]))
    save_analysis(uploaded.name, similarity_score, ai_score, len(flagged), sources)

    st.session_state["result"] = {
        "filename": uploaded.name, "pages": document["pages"],
        "words": len(document["text"].split()), "chunks": len(chunks),
        "similarity_score": similarity_score, "ai_score": ai_score,
        "flagged": flagged, "ai_results": ai_results
    }
    progress.progress(100, text="Analysis complete.")
    st.success("Analysis completed successfully.")

if "result" in st.session_state:
    r = st.session_state["result"]
    st.divider()
    st.subheader("Analysis Overview")
    cols = st.columns(4)
    cols[0].metric("Similarity Risk", f"{r['similarity_score']:.1f}%")
    cols[1].metric("AI-Writing Signal", f"{r['ai_score']:.1f}%")
    cols[2].metric("Flagged Chunks", len(r["flagged"]))
    cols[3].metric("Reference Sources", len(set(x["source"] for x in r["flagged"] if x["source"])))

    import pandas as pd
    import plotly.express as px

    if r["flagged"]:
        st.subheader("Potentially Similar Passages")
        for item in r["flagged"]:
            st.markdown(f"""<div class="flag"><b>Page {item['page']} • {item['section']}</b><br>Similarity: <b>{item['max_similarity']*100:.1f}%</b><br>Source: <b>{item['source'] or 'No source identified'}</b><br>{item['text'][:500]}...</div>""", unsafe_allow_html=True)
            with st.expander("View matching source evidence"):
                for m in item.get("matches", [])[:3]:
                    st.markdown(f"**Similarity:** {m['score']*100:.1f}%")
                    st.write(m["text"])
                    st.caption(f"Source: {m['source']}")
    else:
        st.info("No high-similarity chunks crossed the review threshold.")

    st.subheader("AI-Writing Signals")
    ai_df = pd.DataFrame(r["ai_results"])
    if not ai_df.empty:
        fig = px.bar(ai_df, x="chunk", y="ai_probability", labels={"ai_probability":"AI-writing probability","chunk":"Chunk"})
        fig.update_yaxes(range=[0,1], tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(ai_df[["chunk","page","section","ai_probability","avg_sentence_length","type_token_ratio","punctuation_density"]], use_container_width=True, hide_index=True)

    st.warning("Interpretation: these are automated screening signals. High semantic similarity is not automatically plagiarism, and AI-writing probability is not proof of AI authorship.")
    report_path = create_pdf_report(r)
    with open(report_path, "rb") as f:
        st.download_button("📄 Download PDF Report", f, file_name=Path(report_path).name, mime="application/pdf")
