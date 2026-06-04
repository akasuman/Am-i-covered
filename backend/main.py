from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import os
import uuid
import io
import PyPDF2
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer
from groq import Groq

print("1. Loading passwords...")
load_dotenv()

print("2. Connecting to Database...")
db_client = QdrantClient(url=os.getenv("QDRANT_URL"), api_key=os.getenv("QDRANT_API_KEY"))

print("3. Waking up the AI Translator (This takes a few seconds)...")
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

print("4. Connecting to Groq Llama 3.3...")
llm_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

print("5. Setting up the Databases...")
# Setup Cache Bucket
try:
    db_client.get_collection("chat_cache")
except:
    print("   -> Creating new 'chat_cache' bucket in Qdrant!")
    db_client.create_collection(
        collection_name="chat_cache",
        vectors_config=VectorParams(size=384, distance=Distance.COSINE),
    )

# Setup Policies Bucket
try:
    db_client.get_collection("insurance_policies")
except:
    print("   -> Creating new 'insurance_policies' bucket in Qdrant!")
    db_client.create_collection(
        collection_name="insurance_policies",
        vectors_config=VectorParams(size=384, distance=Distance.COSINE),
    )

print("6. Starting Server...")
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class MessageItem(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    history: List[MessageItem]


# ==========================================
# ROUTE 1: THE CHATBOT
# ==========================================
@app.post("/chat")
async def chat_with_ai(req: ChatRequest):
    latest_message = req.history[-1].content
    query_vector = embedding_model.encode(latest_message).tolist()
    
    # STEP A: CHECK THE CACHE FIRST
    cache_results = db_client.query_points(
        collection_name="chat_cache",
        query=query_vector,
        limit=1
    )
    
    if cache_results.points and cache_results.points[0].score > 0.85:
        print(f"✅ CACHE HIT! (Similarity Score: {cache_results.points[0].score}) - Skipping Llama 3.3!")
        return {"reply": cache_results.points[0].payload['answer']}
    
    print("❌ CACHE MISS. Reading policy and asking Llama 3.3...")

    # STEP B: NORMAL RAG 
    search_response = db_client.query_points(
        collection_name="insurance_policies",
        query=query_vector,
        limit=3 # Grab the top 3 most relevant paragraphs across all uploaded PDFs
    )
    
    found_text = ""
    for point in search_response.points:
        found_text += point.payload['text'] + "\n\n"
        
    system_prompt = f"""
    You are a helpful insurance assistant. Read the following policy document carefully. 
    Answer the user's question ONLY using this document. 
    If the document does not contain the answer, say "I cannot answer this based on the provided policy."

    POLICY DOCUMENT:
    {found_text}
    """
    
    # BUILD THE CONVERSATION HISTORY FOR GROQ
    groq_messages = [
        {"role": "system", "content": system_prompt}
    ]
    
    for msg in req.history:
        role_name = "assistant" if msg.role == "ai" else msg.role
        groq_messages.append({"role": role_name, "content": msg.content})
    
    # Ask Llama 3.3
    chat_completion = llm_client.chat.completions.create(
        messages=groq_messages,
        model="llama-3.3-70b-versatile",
        temperature=0.1
    )
    
    final_answer = chat_completion.choices[0].message.content

    # STEP C: SAVE NEW ANSWER TO CACHE
    db_client.upsert(
        collection_name="chat_cache",
        wait=True, 
        points=[
            PointStruct(
                id=str(uuid.uuid4()), 
                vector=query_vector,  
                payload={"question": latest_message, "answer": final_answer}
            )
        ]
    )
    print("💾 Saved new answer to cache and verified it is searchable!")
    
    return {"reply": final_answer}


# ==========================================
# ROUTE 2: THE PDF UPLOADER
# ==========================================
@app.post("/upload")
async def upload_policy(file: UploadFile = File(...)):
    print(f"📂 Receiving file: {file.filename}")
    
    # 1. Read the PDF file directly from the network upload
    pdf_content = await file.read()
    pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_content))
    
    # 2. Extract all the text from every page
    full_text = ""
    for page in pdf_reader.pages:
        extracted = page.extract_text()
        if extracted:
            full_text += extracted + "\n"
            
    # 3. Chop the text into small "chunks" (1000 characters each)
    chunk_size = 1000
    chunks = [full_text[i:i+chunk_size] for i in range(0, len(full_text), chunk_size)]
    
    print(f"✂️ Sliced PDF into {len(chunks)} searchable chunks.")
    
    # 4. Convert chunks to math and save to Qdrant
    points_to_insert = []
    for chunk in chunks:
        vector = embedding_model.encode(chunk).tolist()
        points_to_insert.append(
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload={
                    "text": chunk,
                    "source": file.filename 
                }
            )
        )
        
    db_client.upsert(
        collection_name="insurance_policies",
        wait=True,
        points=points_to_insert
    )
    
    print("✅ PDF successfully embedded into the database!")
    return {"message": f"Successfully learned {file.filename}!"}