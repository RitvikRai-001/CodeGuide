"""The web version of Code Guide.

Start it with:  python -m uvicorn codeguide.api:app
Then open:      http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI
from pydantic import BaseModel, Field

from codeguide.answer.generate import answer_question

app = FastAPI(title="Code Guide")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


@app.post("/ask")
def ask(body: Question):
    result = answer_question(body.question)
    result.pop("llm_text", None)  # unchecked text is only for us, not for users
    return result
