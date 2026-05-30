import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer
from groq import Groq

# 1. Load all our secret passwords (Qdrant AND Groq)
load_dotenv()
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# 2. Connect to our database and load the AI translator
print("1. Connecting to database...")
db_client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)

print("2. Loading Sentence Translator...")
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

print("3. Connecting to Groq...")
llm_client = Groq(api_key=GROQ_API_KEY)

# 3. The trick question that confused our simple search earlier!
user_query = "What happens if a tree falls on my car?"
print(f"\nUser asks: '{user_query}'")

# 4. Search the database for clues
print("4. Searching database...")
query_vector = embedding_model.encode(user_query).tolist()
search_response = db_client.query_points(
    collection_name="insurance_policies",
    query=query_vector,
    limit=2, 
    query_filter=Filter(
        must=[FieldCondition(key="source", match=MatchValue(value="sample_policy.txt"))]
    )
)

# 5. Gather all the text we found into one big string
found_text = ""
for point in search_response.points:
    found_text += point.payload['text'] + "\n\n"

# 6. Create the "System Prompt"
system_prompt = f"""
You are a helpful insurance assistant. 
Read the following policy document carefully. 
Answer the user's question ONLY using this document. 
If the document does not contain the answer, say "I cannot answer this based on the provided policy."

POLICY DOCUMENT:
{found_text}
"""

# 7. Send the instructions and the question to Groq
print("5. Thinking (Sending to Groq)...\n")
chat_completion = llm_client.chat.completions.create(
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query}
    ],
    model="llama-3.3-70b-versatile",
    temperature=0.1
)

# 8. Print the final answer!
print("--- AI ANSWER ---")
print(chat_completion.choices[0].message.content)