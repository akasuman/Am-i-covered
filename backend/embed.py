from sentence_transformers import SentenceTransformer

# 1. Download and load the AI model that turns text into numbers.
# We are using a fast, lightweight model called 'all-MiniLM-L6-v2'.
print("Loading the AI model (this might take a moment the first time)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# 2. Here is a sample sentence from our insurance policy
sample_text = "Collision coverage pays for damage to your car if you hit another vehicle."

# 3. Tell the model to encode (translate) the text into numbers
embedding_numbers = model.encode(sample_text)

# 4. Print out the results so we can see them!
print("\n--- RESULTS ---")
print(f"Original text: {sample_text}")
print(f"How many numbers are in this list? {len(embedding_numbers)}")
print(f"Here are the first 5 numbers: {embedding_numbers[:5]}")