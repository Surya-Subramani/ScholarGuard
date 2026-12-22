from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REFERENCE_DIR = DATA_DIR / "reference_papers"
DB_DIR = BASE_DIR / "database"
OUTPUT_DIR = BASE_DIR / "reports_output"
VECTOR_DIR = BASE_DIR / "vector_db"
for p in [DATA_DIR, REFERENCE_DIR, DB_DIR, OUTPUT_DIR, VECTOR_DIR]:
    p.mkdir(parents=True, exist_ok=True)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
TOP_K = 5
CHUNK_SIZE = 180
CHUNK_OVERLAP = 30
