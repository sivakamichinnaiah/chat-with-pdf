import hashlib
import html
import io
import os

import streamlit as st
from pypdf import PdfReader
import chromadb
from groq import Groq


# ---------- Settings ----------

st.set_page_config(
    page_title="Chat with your PDF",
    page_icon="📄",
    layout="centered",
)


# ---------- Design ----------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    .stApp {
        background: #F7F8F6;
        font-family: 'Inter', sans-serif;
    }

    .block-container {
        max-width: 760px;
        padding-top: 3rem;
        padding-bottom: 5rem;
    }

    .hero {
        text-align: center;
        margin-bottom: 2rem;
    }

    .pill {
        display: inline-block;
        font-size: 12px;
        font-weight: 600;
        color: #0B6B3B;
        background: #DDF5E7;
        border: 1px solid #BFEBD2;
        padding: 6px 14px;
        border-radius: 999px;
        margin-bottom: 15px;
    }

    .hero h1 {
        font-size: 42px;
        font-weight: 700;
        color: #0F2E2A;
        letter-spacing: -1.5px;
        margin-bottom: 12px;
    }

    .hero p {
        font-size: 16px;
        line-height: 1.6;
        color: #5B6864;
    }

    .stats {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        margin: 20px 0;
    }

    .stat {
        background: white;
        border: 1px solid #E6EAE7;
        border-radius: 14px;
        padding: 15px;
    }

    .stat .v {
        font-size: 22px;
        font-weight: 700;
        color: #0F2E2A;
    }

    .stat .l {
        font-size: 12px;
        color: #6B7672;
    }

    .section-label {
        font-size: 12px;
        font-weight: 600;
        color: #6B7672;
        margin: 25px 0 10px;
        text-transform: uppercase;
    }

    .q-wrap {
        display: flex;
        justify-content: flex-end;
        margin: 20px 0 10px;
    }

    .q {
        background: #0F2E2A;
        color: white;
        padding: 12px 18px;
        border-radius: 18px 18px 4px 18px;
        max-width: 80%;
        line-height: 1.5;
        overflow-wrap: anywhere;
    }

    .a {
        background: white;
        border: 1px solid #E6EAE7;
        border-radius: 18px;
        padding: 18px 20px;
        margin-bottom: 10px;
    }

    .a .tag {
        font-size: 12px;
        font-weight: 600;
        color: #0B6B3B;
        margin-bottom: 8px;
    }

    .a .txt {
        font-size: 16px;
        line-height: 1.7;
        color: #14211E;
        overflow-wrap: anywhere;
    }

    .a.miss {
        background: #FFF8F2;
        border-color: #F6DCC8;
    }

    .a.miss .tag {
        color: #A4471F;
    }

    .a.err {
        background: #FFF4F4;
        border-color: #F3D0D0;
    }

    .a.err .tag {
        color: #A12C2C;
    }

    .src, .chunk {
        background: white;
        border: 1px solid #E6EAE7;
        border-radius: 12px;
        padding: 14px;
        margin-bottom: 10px;
    }

    .src .top {
        display: flex;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 10px;
    }

    .src .badge {
        color: #0B6B3B;
        background: #DDF5E7;
        padding: 4px 9px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
    }

    .src .badge.off {
        color: #6B7672;
        background: #EEF1EF;
    }

    .src .score {
        color: #6B7672;
        font-size: 12px;
    }

    .src .bar {
        height: 5px;
        background: #EEF1EF;
        border-radius: 999px;
        overflow: hidden;
        margin-bottom: 10px;
    }

    .src .bar span {
        display: block;
        height: 100%;
        background: #1FA463;
    }

    .src .bar.off span {
        background: #C9D1CD;
    }

    .src .body, .chunk .body {
        font-size: 14px;
        line-height: 1.6;
        color: #3E4B47;
        overflow-wrap: anywhere;
    }

    .chunk .n {
        font-size: 11px;
        font-weight: 600;
        color: #6B7672;
        margin-bottom: 6px;
    }

    .empty {
        text-align: center;
        color: #6B7672;
        font-size: 14px;
        padding: 25px 18px;
        border: 1px dashed #D5DCD8;
        border-radius: 16px;
        background: #FBFCFB;
        margin-top: 12px;
    }

    .warn-card {
        background: #FFF8F2;
        border: 1px solid #F6DCC8;
        color: #7A3A17;
        border-radius: 14px;
        padding: 14px 16px;
    }

    .foot {
        text-align: center;
        font-size: 12px;
        color: #8A9591;
        margin-top: 35px;
    }

    div[data-testid="stExpander"] details {
        background: white;
        border: 1px solid #E6EAE7;
        border-radius: 14px;
    }

    [data-testid="stFileUploaderDropzone"] {
        background: white;
        border: 1.5px dashed #BFD9CB;
        border-radius: 16px;
        padding: 20px;
    }

    @media (max-width: 640px) {
        .stats {
            grid-template-columns: repeat(2, 1fr);
        }

        .hero h1 {
            font-size: 34px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- STEP 3, 4, 5: READ, CUT, STORE ----------
@st.cache_resource(show_spinner=False)
def prepare(pdf_bytes, file_id):
    # STEP 3: Read the PDF
    reader = PdfReader(io.BytesIO(pdf_bytes))

    text = ""

    for page in reader.pages:
        text += page.extract_text() or ""

    # STEP 4: Split text into overlapping chunks
    if len(text) < 3000:
        size, step = 100, 80
    else:
        size, step = 1000, 800

    chunks = []

    for i in range(0, len(text), step):
        chunks.append(text[i:i + size])

    # STEP 5: Store chunks in ChromaDB
    client = chromadb.Client()

    collection = client.get_or_create_collection(
        f"notes_{file_id}"
    )

    if chunks:
        collection.upsert(
            documents=chunks,
            ids=[str(i) for i in range(len(chunks))]
        )

    return len(reader.pages), len(text), chunks, collection


# ---------- STEP 6, 7: SEARCH AND ASK ----------
def ask(question, collection):
    # STEP 6: Search for relevant chunks
    count = collection.count()

    if count == 0:
        return {
            "question": question,
            "answer": "No text chunks are available to search.",
            "error": False,
            "found": []
        }

    results = collection.query(
        query_texts=[question],
        n_results=min(3, count)
    )

    found = list(
        zip(
            results["documents"][0],
            results["distances"][0]
        )
    )

    picked = [doc for doc, distance in found[:2]]

    # STEP 7: Ask Groq AI using the selected chunks
    notes = "\n\n".join(picked)

    prompt = f"""
Answer ONLY using these notes.
If the answer is not in the notes, say "Not in your notes."

Notes:
{notes}

Question:
{question}
"""

    try:
        if (
            not GROQ_API_KEY
            or GROQ_API_KEY == "PASTE_YOUR_GROQ_KEY"
        ):
            raise ValueError(
                "Please configure your Groq API key."
            )

        ai = Groq(api_key=st.secrets["GROQ_API_KEY"])

        response = ai.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        answer = (
            response.choices[0].message.content or ""
        )

        error = False

    except Exception as exc:
        answer = (
            "Couldn't reach the AI. Check your Groq API key "
            f"and connection. Details: {exc}"
        )

        error = True

    return {
        "question": question,
        "answer": answer,
        "error": error,
        "found": found
    }


# ---------- HELPER FUNCTIONS ----------
def match_percent(distance):
    return max(
        0,
        min(100, round((1 - distance / 2) * 100))
    )


def clean(text):
    return html.escape(
        text.replace("\n", " ").strip()
    )


# ---------- PAGE ----------
st.markdown(
    """
    <div class="hero">
        <div class="pill">
            RAG · Retrieval-Augmented Generation
        </div>
        <h1>Chat with your PDF</h1>
        <p>
            Upload a PDF and ask as many questions as you like.
            Answers come only from your document.
            If it isn't there, the app says so.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

uploaded = st.file_uploader(
    "Upload your PDF",
    type="pdf"
)

if "messages" not in st.session_state:
    st.session_state.messages = []

if uploaded is None:
    st.session_state.messages = []
    st.session_state.file_id = None

    st.markdown(
        """
        <div class="empty">
            Upload a PDF above to get started.
            College notes, a company policy, a story:
            anything with real text.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.chat_input(
        "Upload a PDF first...",
        disabled=True
    )

    st.markdown(
        """
        <div class="foot">
            Read → Cut → Store → Search → Ask
            · Built with RAG by Siva
        </div>
        """,
        unsafe_allow_html=True
    )

    st.stop()


# ---------- PROCESS UPLOADED PDF ----------
pdf_bytes = uploaded.getvalue()

file_id = hashlib.md5(
    pdf_bytes
).hexdigest()[:16]

if st.session_state.get("file_id") != file_id:
    st.session_state.file_id = file_id
    st.session_state.messages = []

with st.spinner(
    "Reading, cutting and storing your PDF..."
):
    pages, characters, chunks, collection = prepare(
        pdf_bytes,
        file_id
    )


# ---------- SHOW PDF STATISTICS ----------
st.markdown(
    f"""
    <div class="stats">
        <div class="stat">
            <div class="v">{pages}</div>
            <div class="l">Pages read</div>
        </div>

        <div class="stat">
            <div class="v">{characters:,}</div>
            <div class="l">Characters</div>
        </div>

        <div class="stat">
            <div class="v">{len(chunks)}</div>
            <div class="l">Chunks</div>
        </div>

        <div class="stat">
            <div class="v">{collection.count()}</div>
            <div class="l">Stored</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# ---------- CHECK EXTRACTED TEXT ----------
if characters == 0:
    st.markdown(
        """
        <div class="warn-card">
            <b>No text found in this PDF.</b>
            It may be a scanned image.
            Try a PDF with selectable text.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.chat_input(
        "This PDF has no text...",
        disabled=True
    )

    st.stop()


# ---------- SHOW CHUNKS ----------
with st.expander("How your PDF was prepared"):
    for n, chunk in enumerate(chunks[:50]):
        st.markdown(
            f"""
            <div class="chunk">
                <div class="n">Chunk {n}</div>
                <div class="body">{clean(chunk)}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    if len(chunks) > 50:
        st.caption(
            f"Showing the first 50 of {len(chunks)} chunks."
        )


# ---------- SHOW CHAT HISTORY ----------
if not st.session_state.messages:
    st.markdown(
        """
        <div class="empty">
            Ask your first question below.
            Every answer shows the relevant parts
            of the PDF it came from.
        </div>
        """,
        unsafe_allow_html=True
    )

else:
    st.markdown(
        '<div class="section-label">Conversation</div>',
        unsafe_allow_html=True
    )

    for message in st.session_state.messages:
        st.markdown(
            f"""
            <div class="q-wrap">
                <div class="q">
                    {clean(message["question"])}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if message["error"]:
            kind = "a err"
            tag = "Something went wrong"

        elif (
            "not in your notes"
            in message["answer"].lower()
        ):
            kind = "a miss"
            tag = "Not found in your PDF"

        else:
            kind = "a"
            tag = "Answer · from your PDF"

        st.markdown(
            f"""
            <div class="{kind}">
                <div class="tag">{tag}</div>
                <div class="txt">
                    {clean(message["answer"])}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        used_count = min(
            2,
            len(message["found"])
        )

        with st.expander(
            f"Sources · {used_count} chunks used"
        ):
            for rank, (doc, distance) in enumerate(
                message["found"]
            ):
                used = rank < 2

                labels = [
                    "Best match",
                    "2nd match",
                    "Not used"
                ]

                label = labels[min(rank, 2)]

                percent = match_percent(distance)

                badge_class = "" if used else " off"
                bar_class = "" if used else " off"

                st.markdown(
                    f"""
                    <div class="src">
                        <div class="top">
                            <span class="badge{badge_class}">
                                {label}
                            </span>

                            <span class="score">
                                {percent}% match ·
                                distance {distance:.3f}
                            </span>
                        </div>

                        <div class="bar{bar_class}">
                            <span style="width:{percent}%"></span>
                        </div>

                        <div class="body">
                            {clean(doc)}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )


# ---------- CLEAR CHAT ----------
if st.session_state.messages:
    left, right = st.columns([3, 1])

    with right:
        if st.button("Clear chat"):
            st.session_state.messages = []
            st.rerun()


# ---------- ASK A QUESTION ----------
question = st.chat_input(
    "Ask a question about your PDF..."
)

if question:
    with st.spinner("Reading your notes..."):
        result = ask(question, collection)

        st.session_state.messages.append(result)

    st.rerun()


# ---------- FOOTER ----------
st.markdown(
    """
    <div class="foot">
        Read → Cut → Store → Search → Ask
        · Built with RAG by Siva
    </div>
    """,
    unsafe_allow_html=True
)
