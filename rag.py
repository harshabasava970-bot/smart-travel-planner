"""
RAG (Retrieval Augmented Generation) Implementation
Supports both OpenAI and Groq (free) as LLM providers.
Set USE_GROQ=true in .env to use Groq for free.
"""

import os
from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.document_loaders import TextLoader, DirectoryLoader
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Set HuggingFace token for faster downloads ──────────────
# Load .env first so HF_TOKEN is available before model download
from dotenv import load_dotenv
load_dotenv()

hf_token = os.getenv("HF_TOKEN", "")
if hf_token and hf_token != "your_huggingface_token_here":
    os.environ["HUGGINGFACEHUB_API_TOKEN"] = hf_token
    os.environ["HF_TOKEN"] = hf_token
    # Set token for huggingface_hub library directly
    try:
        from huggingface_hub import login
        login(token=hf_token, add_to_git_credential=False)
        logger.info("HuggingFace token set — faster downloads enabled ✅")
    except Exception:
        os.environ["HF_TOKEN"] = hf_token
        logger.info("HuggingFace token set via env ✅")
else:
    logger.warning("HF_TOKEN not set — downloads may be slow")


class TravelRAG:
    """
    Travel RAG system supporting OpenAI and Groq (free) as LLM backends.
    """

    def __init__(self, openai_api_key: str = None, groq_api_key: str = None):
        self.openai_api_key = openai_api_key
        self.groq_api_key   = groq_api_key
        self.embeddings     = None
        self.vectorstore    = None
        self.rag_chain      = None
        self.knowledge_base_path = "knowledge_base"
        self._initialize_rag()

    # ──────────────────────────────────────────
    def _initialize_rag(self):
        logger.info("Initializing RAG system...")

        documents = self._load_documents()
        logger.info(f"Loaded {len(documents)} documents")

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=200
        )
        texts = splitter.split_documents(documents)
        logger.info(f"Split into {len(texts)} text chunks")

        # ── FREE local embeddings (no API key needed) ──
        # Uses sentence-transformers model downloaded once to your machine
        logger.info("Loading local embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",   # small, fast, accurate
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        logger.info("Local embedding model loaded ✅")

        self.vectorstore = FAISS.from_documents(
            documents=texts, embedding=self.embeddings
        )
        logger.info("FAISS vector store created successfully")

        self._setup_rag_chain()
        logger.info("RAG system initialized successfully!")

    # ──────────────────────────────────────────
    def _load_documents(self) -> List:
        if not os.path.exists(self.knowledge_base_path):
            raise FileNotFoundError(
                f"Knowledge base folder '{self.knowledge_base_path}' not found"
            )

        loader = DirectoryLoader(
            self.knowledge_base_path,
            glob="**/*.txt",
            loader_cls=TextLoader,
            loader_kwargs={"encoding": "utf-8"},
        )
        documents = loader.load()

        if not documents:
            raise ValueError("No documents found in knowledge_base folder")

        return documents

    # ──────────────────────────────────────────
    def _setup_rag_chain(self):
        """
        Build the RAG chain.
        Uses Groq (free) if GROQ_API_KEY is set, otherwise falls back to OpenAI.
        """

        # ── Choose LLM ──────────────────────────
        use_groq = bool(
            self.groq_api_key
            and self.groq_api_key != "your_groq_api_key_here"
        )

        if use_groq:
            try:
                from langchain_groq import ChatGroq
                llm = ChatGroq(
                    model_name="llama-3.1-8b-instant",   # current free model on Groq
                    temperature=0.7,
                    groq_api_key=self.groq_api_key,
                )
                logger.info("Using Groq (llama-3.1-8b-instant) as LLM — FREE tier")
            except ImportError:
                logger.warning(
                    "langchain-groq not installed. "
                    "Run: pip install langchain-groq  — falling back to OpenAI"
                )
                use_groq = False

        if not use_groq:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model_name="gpt-3.5-turbo",
                temperature=0.7,
                openai_api_key=self.openai_api_key,
            )
            logger.info("Using OpenAI (gpt-3.5-turbo) as LLM")

        # ── Prompt ──────────────────────────────
        prompt_template = """You are an expert travel planner for South India.
Use the context below to answer the travel planning question.

Context:
{context}

Question: {question}

Provide a comprehensive travel plan with these sections:
1. Best Route - optimal path with distance and duration
2. Transport Options - bus, train, flight, taxi with fares
3. Estimated Travel Time - for each transport mode
4. Weather Advice - what to expect and what to pack
5. Travel Tips - important tips specific to this journey

Answer:"""

        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"],
        )

        retriever = self.vectorstore.as_retriever(search_kwargs={"k": 5})

        def format_docs(docs):
            return "\n\n".join(doc.page_content for doc in docs)

        # Modern LCEL chain (no deprecated RetrievalQA)
        self.rag_chain = (
            {"context": retriever | format_docs, "question": RunnablePassthrough()}
            | prompt
            | llm
            | StrOutputParser()
        )

        logger.info("RAG chain ready")

    # ──────────────────────────────────────────
    def get_travel_plan(
        self, source: str, destination: str, weather_info: str = ""
    ) -> Dict:
        try:
            query = (
                f"Plan travel from {source} to {destination}. "
                f"Current weather at destination: {weather_info}. "
                f"Include best route, all transport options with fares, "
                f"travel time, weather advice, and safety tips."
            )
            logger.info(f"Processing: {source} -> {destination}")
            answer = self.rag_chain.invoke(query)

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
        try:
            docs = self.vectorstore.similarity_search(query, k=k)
            return [doc.page_content for doc in docs]
        except Exception as e:
            logger.error(f"Error searching: {str(e)}")
            return []


# ──────────────────────────────────────────────
# Quick test — run:  python rag.py
# ──────────────────────────────────────────────
def test_rag_system():
    from dotenv import load_dotenv
    load_dotenv()

    groq_key = os.getenv("GROQ_API_KEY", "")

    if not groq_key or groq_key == "your_groq_api_key_here":
        print("❌ GROQ_API_KEY missing in .env")
        print("   Get it FREE (no card) at: https://console.groq.com")
        return

    print("ℹ️  Using Groq as LLM (FREE) + local embeddings (FREE)")

    try:
        print("🔄 Testing RAG system...")
        rag = TravelRAG(groq_api_key=groq_key)
        print("✅ RAG system initialized successfully!")

        print("\n🔄 Testing travel plan generation...")
        result = rag.get_travel_plan("Chennai", "Madurai", "Sunny, 32°C")

        if result["success"]:
            print("✅ Travel plan generated successfully!")
            print(f"\n📍 Route: {result['source']} → {result['destination']}")
            print(f"\n📝 Plan:\n{result['travel_plan']}")
        else:
            print(f"❌ {result.get('message')}")
            print(f"   Detail: {result.get('error')}")

    except Exception as e:
        print(f"❌ Test failed: {str(e)}")


if __name__ == "__main__":
    test_rag_system()
