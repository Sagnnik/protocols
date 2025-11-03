"""
Server Sent Events test code:
- Stream responses back from ollama
- running ollama on doker:
    docker run -d --gpus=all \
    -v ollamamodels:/root/.ollama \
    -p 11434:11434
    --name ollama
    ollama/ollama
- download ollama python sdk
- tested with postman
"""

from fastapi import FastAPI, Body
from fastapi.responses import StreamingResponse
from ollama import AsyncClient
from pydantic import BaseModel

app = FastAPI(title="SSE test with Ollama")

@app.get("/")
async def health():
    return {"ok": True}

@app.post("/chat")
async def chat_endpoint(payload: str = Body(..., embed=True)):
    client = AsyncClient(host="http://localhost:11434")

    stream = await client.chat(
        model = "qwen2.5:0.5b",
        messages=[{'role': 'user', "content": payload}],
        stream=True,
    )
   
   # Generating events from stream. SSE stream ends with \n\n
   # LLM generated chunk is words with space before: "message": {"role": "assistant", content": " word"}, ...
    async def event_gen():
        async for chunk in stream:
            content = chunk.get("message", {}).get("content")
            if content:
                yield f"data: {content}\n\n"
        yield "event: done\ndata: [DONE]\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")

   
# Chunks each word with a space before, eg.: " word"
# for chunk in stream:
#   print(chunk['message'])