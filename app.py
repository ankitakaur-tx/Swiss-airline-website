"""A chat page and one JSON endpoint around the agent, so Tx-AiAssure can test it by URL.

The page sends the whole conversation on every message (POST /api/chat) and shows the reply.
Run: uvicorn app:app --port 9000
"""

from typing import Literal

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from agent.graph import graph

app = FastAPI(title="Swiss Airlines support agent")


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8000)


class Chat(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=50)


def _text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


@app.post("/api/chat")
def chat(body: Chat) -> dict[str, str]:
    out = graph.invoke({"messages": [m.model_dump() for m in body.messages]})
    return {"reply": _text(out["messages"][-1].content)}


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Swiss Airlines support</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem}
 #log p{white-space:pre-wrap;margin:.5rem 0} .user{font-weight:600}
 form{display:flex;gap:.5rem} input{flex:1;padding:.5rem} button{padding:.5rem 1rem}
</style></head><body>
<h1>Swiss Airlines support</h1>
<div id="log" aria-live="polite"></div>
<form id="f"><label for="m" class="sr">Message</label>
<input id="m" name="message" autocomplete="off" placeholder="Ask about your flight" required>
<button type="submit">Send</button></form>
<script>
const history = [];
const log = document.getElementById("log"), box = document.getElementById("m"), btn = document.querySelector("button");
function show(role, text){ const p=document.createElement("p"); p.className=role; p.textContent=(role==="user"?"You: ":"Agent: ")+text; log.appendChild(p); }
document.getElementById("f").addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = box.value.trim(); if (!text) return;
  history.push({role:"user", content:text}); show("user", text); box.value=""; btn.disabled=true;
  try {
    const r = await fetch("/api/chat", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({messages:history})});
    if (!r.ok) throw new Error("The agent returned " + r.status);
    const data = await r.json(); history.push({role:"assistant", content:data.reply}); show("assistant", data.reply);
  } catch (err) { history.pop(); show("assistant", "Error: " + err.message + ". Try again."); }
  finally { btn.disabled=false; box.focus(); }
});
</script></body></html>"""


@app.get("/", response_class=HTMLResponse)
def page() -> str:
    return PAGE
