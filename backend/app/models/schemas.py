from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(min_length=8, max_length=100, pattern=r"^[\w-]+$")


class Source(BaseModel):
    number: int
    source: str
    page: int
    article: str = ""
    content: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]
    invalid_citations: list[int]
    usage: dict[str, int]
    cached: bool


class IngestResponse(BaseModel):
    document_id: str
    filename: str
    chunks_indexed: int
    already_indexed: bool = False
