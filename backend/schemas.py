from typing import Literal

from pydantic import BaseModel, Field, model_validator

Method = Literal["Combined", "BM25", "TF-IDF"]


class Config(BaseModel):
    method: Method = "Combined"
    k: int = Field(5, ge=1, le=50)
    size: int = Field(300, ge=20, le=3000)
    overlap: int = Field(50, ge=0)
    strategy: Literal["Sentence", "Paragraph", "Fixed"] = "Sentence"
    threshold: float = Field(0, ge=0, le=1)
    max_mb: int = Field(40, ge=1, le=200)
    length: int = Field(3, ge=1, le=12)
    theme: Literal["Dark", "Light"] = "Dark"
    history: bool = True

    @model_validator(mode="after")
    def validate_size(self):
        if self.overlap >= self.size:
            raise ValueError("Overlap must be smaller than chunk size")
        return self


class Query(BaseModel):
    ids: list[int] | None = None
    collection: int | None = None
    query: str = Field("", max_length=2000)
    method: Method | None = None
    k: int | None = Field(None, ge=1, le=50)
    exact: bool = False
    type: str = ""
    chat: int | None = None
    previous: str = ""
    sections: list[str] = []
    length: int = Field(5, ge=1, le=50)


class Edit(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    notes: str | None = None
    ids: list[int] | None = None
    clear: bool = False
    content: str = ""
