from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# Example emotion vectors

text_vector = np.array([[0.80, 0.10, 0.05, 0.05]])
face_vector = np.array([[0.20, 0.60, 0.10, 0.10]])

# Calculate similarity

similarity = cosine_similarity(text_vector, face_vector)[0][0]

# Discordance = opposite of similarity

discordance = 1 - similarity

print(f"Similarity Score: {similarity:.3f}")
print(f"Discordance Score: {discordance:.3f}")

# Interpretation

if discordance > 0.5:
    print("Possible emotional masking detected.")
else:
    print("Emotional signals appear aligned.")