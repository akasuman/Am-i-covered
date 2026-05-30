import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, PayloadSchemaType
from sentence_transformers import SentenceTransformer

# 1. Bring in the chunking tool we wrote yesterday!
from chunker import process_document

# 2. Load the hidden secrets from our .env file
load_dotenv()
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

# 3. Connect to our Qdrant Cloud Database
print("Connecting to Qdrant Cloud...")
client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
collection_name = "insurance_policies"

# 4. Modern way to create a collection (Fixes the warning!)
print(f"Creating collection: {collection_name}...")
if client.collection_exists(collection_name):
    client.delete_collection(collection_name)

client.create_collection(
    collection_name=collection_name,
    vectors_config=VectorParams(size=384, distance=Distance.COSINE),
)

# ---------------------------------------------------------
# 4.5 THE FIX: Tell the database to index our "source" tags!
print("Building a searchable index for our metadata...")
client.create_payload_index(
    collection_name=collection_name,
    field_name="source",
    field_schema=PayloadSchemaType.KEYWORD,
)
# ---------------------------------------------------------

# 5. Load our AI Translator model
print("Loading AI model...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# 6. Get our chunks from our text file
print("Chopping up the document...")
policy_path = "../data/sample_policy.txt"
chunks = process_document(policy_path)

# 7. Translate each chunk and prepare it for the database
points = []
print("Translating words to numbers and preparing points...")

for i, chunk in enumerate(chunks):
    vector_numbers = model.encode(chunk["content"]).tolist()
    
    point = PointStruct(
        id=i,
        vector=vector_numbers,
        payload={
            "text": chunk["content"],
            "source": chunk["metadata"]["source_document"]
        }
    )
    points.append(point)

# 8. Upload everything to the cloud!
print("Uploading to the cloud database...")
client.upsert(
    collection_name=collection_name,
    points=points
)

print("Success! Your database is now populated and indexed.")