import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer

# 1. Load our secret passwords
load_dotenv()
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

# 2. Connect to the cloud and load the AI translator
print("Connecting to database and loading AI...")
client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
model = SentenceTransformer('all-MiniLM-L6-v2')

# 3. The question we want to ask
user_query = "What happens if a tree falls on my car?"
print(f"\nQuestion: {user_query}")

# 4. Translate the English question into math (a vector)
query_vector = model.encode(user_query).tolist()

# 5. Search the database using the new modern query_points command!
print("Searching for the best match...")
search_response = client.query_points(
    collection_name="insurance_policies",
    query=query_vector,
    limit=1, # We only want the single best answer
    
    # 6. The Magic: Metadata Filtering!
    query_filter=Filter(
        must=[
            FieldCondition(
                key="source",
                match=MatchValue(value="sample_policy.txt")
            )
        ]
    )
)

# Extract the list of matches from the response object
search_results = search_response.points

# 7. Print the results to the screen
print("\n--- RESULTS ---")
if len(search_results) > 0:
    best_match = search_results[0]
    print(f"Match Score: {best_match.score} (Higher is better)")
    print(f"Found in file: {best_match.payload['source']}")
    print(f"Text: {best_match.payload['text']}")
else:
    print("No matches found.")