"""
RAG Implementation using TF-IDF + Groq (no FAISS, no sentence-transformers, no Rust deps)
Pure Python + scikit-learn — works on any platform including Render free tier.
"""

import os
import re
import logging
from typing import List, Dict
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Document:
    """Simple document container."""
    def __init__(self, content: str, metadata: dict = None):
        self.page_content = content
        self.metadata = metadata or {}


class TravelRAG:
    """
    Travel RAG system using TF-IDF retrieval + Groq LLM.
    No FAISS, no sentence-transformers, no Rust compilation needed.
    """

    def __init__(self, groq_api_key: str = None, openai_api_key: str = None):
        self.groq_api_key = groq_api_key
        self.knowledge_base_path = "knowledge_base"
        self.documents: List[Document] = []
        self.chunks: List[str] = []
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=10000,
            stop_words='english',
        )
        self.tfidf_matrix = None
        self.llm = None
        self.chain = None
        self._initialize_rag()

    def _load_documents(self) -> List[Document]:
        kb_path = Path(self.knowledge_base_path)
        if not kb_path.exists():
            raise FileNotFoundError(f"Knowledge base folder '{self.knowledge_base_path}' not found")

        docs = []
        for txt_file in sorted(kb_path.glob("**/*.txt")):
            try:
                content = txt_file.read_text(encoding="utf-8")
                docs.append(Document(content=content, metadata={"source": txt_file.name}))
                logger.info(f"Loaded: {txt_file.name} ({len(content)} chars)")
            except Exception as e:
                logger.warning(f"Could not read {txt_file}: {e}")

        if not docs:
            raise ValueError("No .txt files found in knowledge_base folder")
        return docs

    def _split_into_chunks(self, documents: List[Document], chunk_size: int = 800, overlap: int = 100) -> List[str]:
        chunks = []
        for doc in documents:
            text = doc.page_content
            # Split on double newlines first (paragraphs)
            paragraphs = re.split(r'\n\n+', text)
            current = ""
            for para in paragraphs:
                if len(current) + len(para) < chunk_size:
                    current += "\n\n" + para if current else para
                else:
                    if current.strip():
                        chunks.append(current.strip())
                    # Overlap: keep last overlap chars
                    current = current[-overlap:] + "\n\n" + para if overlap else para
            if current.strip():
                chunks.append(current.strip())
        return chunks

    def _initialize_rag(self):
        logger.info("Initializing RAG system (TF-IDF + Groq)...")

        # Load and chunk documents
        documents = self._load_documents()
        logger.info(f"Loaded {len(documents)} documents")

        self.chunks = self._split_into_chunks(documents)
        logger.info(f"Split into {len(self.chunks)} chunks")

        # Build TF-IDF index
        self.tfidf_matrix = self.vectorizer.fit_transform(self.chunks)
        logger.info(f"TF-IDF matrix: {self.tfidf_matrix.shape}")

        # Setup Groq LLM
        self.llm = ChatGroq(
            model_name="llama-3.1-8b-instant",
            temperature=0.7,
            groq_api_key=self.groq_api_key,
        )

        # Build chain
        prompt = PromptTemplate(
            template="""You are an expert travel planner for South India.
Use the context below to answer the travel planning question.

Context:
{context}

Question: {question}

Provide a comprehensive travel plan with:
1. Best Route - optimal path with distance and duration
2. Transport Options - bus, train, flight, taxi with fares
3. Estimated Travel Time - for each transport mode
4. Weather Advice - what to expect and what to pack
5. Travel Tips - important tips specific to this journey

Answer:""",
            input_variables=["context", "question"],
        )

        self.chain = prompt | self.llm | StrOutputParser()
        logger.info("RAG system initialized successfully!")

    def _similarity_search(self, query: str, k: int = 5) -> List[str]:
        """Find top-k most relevant chunks using TF-IDF cosine similarity."""
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        top_indices = scores.argsort()[-k:][::-1]
        return [self.chunks[i] for i in top_indices if scores[i] > 0]

    def get_travel_plan(self, source: str, destination: str, weather_info: str = "") -> Dict:
        try:
            query = (
                f"Plan travel from {source} to {destination}. "
                f"Weather at destination: {weather_info}. "
                f"Include best route, all transport options with fares, "
                f"travel time, weather advice, and safety tips."
            )
            logger.info(f"Processing: {source} -> {destination}")

            relevant_chunks = self._similarity_search(query, k=5)
            context = "\n\n---\n\n".join(relevant_chunks) if relevant_chunks else "No specific route data found."

            answer = self.chain.invoke({"context": context, "question": query})

            return {
                "success": True,
                "source": source,
                "destination": destination,
                "travel_plan": answer,
                "weather_included": bool(weather_info),
            }
        except Exception as e:
            logger.error(f"Error generating travel plan: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate travel plan. Please try again.",
            }

    def search_similar_routes(self, query: str, k: int = 3) -> List[str]:
        return self._similarity_search(query, k)
