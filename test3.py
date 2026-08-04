from openai import OpenAI

client = OpenAI(
    base_url="https://model-broker.aviator-model.bp.anthos.otxlab.net/",
    api_key="sk-aOyZlqdsY0olzXjequGb2w",
)

response = client.chat.completions.create(
    model="llama-3.3-70b",
    messages=[
        {"role": "user", "content": "Hello"}
    ],
)

print(response.choices[0].message.content)