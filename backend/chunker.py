import json
import os

def process_document(file_path):
    # 1. Open and read the text file
    with open(file_path, 'r') as file:
        document_text = file.read()

    # 2. Split the text into chunks wherever there is a double blank line (\n\n)
    # This ensures we don't accidentally cut a sentence in half!
    raw_sections = document_text.split('\n\n')
    
    final_chunks = []
    
    # 3. Loop through our chopped up sections and clean them up
    for section in raw_sections:
        clean_text = section.strip()
        
        # If the section isn't empty, add it to our list with some metadata tags
        if clean_text:
            final_chunks.append({
                "content": clean_text,
                "metadata": {
                    "source_document": "sample_policy.txt"
                }
            })
            
    return final_chunks

# This is the starting point of our script
if __name__ == "__main__":
    # Point the script to the data folder we made earlier
    policy_path = "../data/sample_policy.txt"
    
    # Run our function
    chunks = process_document(policy_path)
    
    # Print the results so we can see what the computer did
    print(f"Success! Chopped the document into {len(chunks)} chunks.\n")
    print(json.dumps(chunks, indent=2))