from groq import Groq
client = Groq()
r = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[{"role": "user", "content": "Say hello in five words."}],
    reasoning_effort="low",
)
print(r.choices[0].message.content)