from practice_api import ask

QUESTIONS = [
    "What is a token?",
    "What is a context window?",
    "What does temperature change?",
    "What is a system prompt?",
    "What is a stack trace?",
]

for question in QUESTIONS:
    print(f"\nQ: {question}")
    try:
        answer = ask(question)
        print(f"A: {answer}")
        
    except Exception as error:
        # print("Something went wrong.")
        print(f"Something went wrong: {type(error).__name__} {error}.")
