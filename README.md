# ScholarGuard

A local-first final-year Data Science/NLP project for academic-integrity screening.

## Features
- PDF/DOCX upload
- Semantic embeddings with Sentence Transformers
- Local FAISS reference-corpus search
- Explainable source matching
- Stylometric AI-writing signals
- SQLite history
- Plotly visualization
- PDF reports

## Run in VS Code

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Use the Reference Corpus page to index permitted papers before testing semantic similarity.

## Important
Similarity is a screening signal, not a finding of plagiarism. AI-writing probability is a probabilistic signal and not proof of AI authorship.
