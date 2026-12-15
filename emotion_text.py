from transformers import pipeline

classifier = pipeline(
    "text-classification",
    model="j-hartmann/emotion-english-distilroberta-base",
    top_k=None
)

text = input("Enter journal entry: ")

results = classifier(text)

print("\nEmotion Analysis:\n")

for emotion in results[0]:
    print(f"{emotion['label']} : {emotion['score']:.3f}")