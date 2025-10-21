from fastapi import FastAPI, HTTPException, Query, Body, Response
from pydantic import BaseModel
from typing import Optional, Dict, Any
from hashlib import sha256
from datetime import datetime, timezone
import re
import os

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), reload=True)


app = FastAPI(title="String Analyzer API - HNG Stage 1")


database: Dict[str, Dict[str, Any]] = {}

class StringInput(BaseModel):
    value: str

def analyze_string(value: str) -> Dict[str, Any]:
    v = value.strip()
    lower_v = v.lower()
    char_freq: Dict[str, int] = {}
    for ch in v:
        char_freq[ch] = char_freq.get(ch, 0) + 1

    h = sha256(v.encode("utf-8")).hexdigest()
    return {
        "length": len(v),
        "is_palindrome": lower_v == lower_v[::-1],
        "unique_characters": len(set(v)),
        "word_count": len(v.split()),
        "sha256_hash": h,
        "character_frequency_map": char_freq
    }


def make_record(value: str) -> Dict[str, Any]:
    props = analyze_string(value)
    created_at = datetime.now(timezone.utc).isoformat()
    return {
        "id": props["sha256_hash"],
        "value": value,
        "properties": props,
        "created_at": created_at
    }


from pydantic import BaseModel

class StringInput(BaseModel):
    value: str

@app.post("/strings", status_code=201)
async def create_string(payload: StringInput):
    """
    Create a new string record with analysis.
    - 400: Missing 'value' or empty
    - 409: Duplicate
    - 422: Invalid type
    - 201: Success
    """
    cleaned = payload.value.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="'value' cannot be empty")

    h = sha256(cleaned.encode("utf-8")).hexdigest()

    if h in database:
        raise HTTPException(status_code=409, detail="String already exists in the system")

    record = make_record(cleaned)
    database[h] = record

    return record


@app.get("/strings/{string_value}")
async def get_string(string_value: str):
    if not isinstance(string_value, str) or string_value.strip() == "":
        raise HTTPException(status_code=400, detail="Invalid string_value parameter")

    h = sha256(string_value.encode("utf-8")).hexdigest()
    if h not in database:
        raise HTTPException(status_code=404, detail="String does not exist in the system")
    return database[h]


@app.get("/strings")
async def list_strings(
    is_palindrome: Optional[bool] = Query(None),
    min_length: Optional[int] = Query(None, ge=0),
    max_length: Optional[int] = Query(None, ge=0),
    word_count: Optional[int] = Query(None, ge=0),
    contains_character: Optional[str] = Query(None)
):
    results = list(database.values())

    if is_palindrome is not None:
        results = [r for r in results if r["properties"]["is_palindrome"] == is_palindrome]
    if min_length is not None:
        results = [r for r in results if r["properties"]["length"] >= min_length]
    if max_length is not None:
        results = [r for r in results if r["properties"]["length"] <= max_length]
    if word_count is not None:
        results = [r for r in results if r["properties"]["word_count"] == word_count]
    if contains_character is not None:
        if len(contains_character) == 0:
            raise HTTPException(status_code=400, detail="contains_character must be a non-empty string")
        ch = contains_character[0]  
        results = [r for r in results if ch in r["value"]]

    return {
        "data": results,
        "count": len(results),
        "filters_applied": {
            "is_palindrome": is_palindrome,
            "min_length": min_length,
            "max_length": max_length,
            "word_count": word_count,
            "contains_character": contains_character
        }
    }


import re

def parse_nl_query(query: str) -> dict:
    """
    Parses a natural language string query into structured filters.
    Returns a dictionary like:
    {
        "is_palindrome": True,
        "min_length": 3,
        "max_length": 10,
        "word_count": 1,
        "contains_character": "a"
    }
    """
    query = query.lower()
    filters = {}


    if "palindromic" in query:
        filters["is_palindrome"] = True
    elif "not palindromic" in query:
        filters["is_palindrome"] = False

    word_count_map = {
        "single": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5
    }
    for word, count in word_count_map.items():
        if f"{word} word" in query:
            filters["word_count"] = count
            break


    match = re.search(r"at least (\d+) characters", query)
    if match:
        filters["min_length"] = int(match.group(1))


    match = re.search(r"no more than (\d+) characters", query)
    if match:
        filters["max_length"] = int(match.group(1))

    match = re.search(r"(contains|has the letter) ['\"]?([a-z])['\"]?", query)
    if match:
        filters["contains_character"] = match.group(2)

    return filters




@app.get("/strings/filter-by-natural-language")
async def filter_by_natural_language(query: str = Query(..., min_length=1)):
    try:
        parsed = parse_nl_query(query)
    except ValueError:
        raise HTTPException(status_code=400, detail="Unable to parse natural language query")

    results = list(database.values())

    for key, val in parsed.items():
        if key == "is_palindrome":
            results = [r for r in results if r["properties"]["is_palindrome"] == val]
        elif key == "min_length":
            results = [r for r in results if r["properties"]["length"] >= val]
        elif key == "max_length":
            results = [r for r in results if r["properties"]["length"] <= val]
        elif key == "word_count":
            results = [r for r in results if r["properties"]["word_count"] == val]
        elif key == "contains_character":
            results = [r for r in results if val.lower() in r["value"].lower()]

    return {
        "data": results,
        "count": len(results),
        "interpreted_query": {
            "original": query,
            "parsed_filters": parsed
        }
    }



@app.delete("/strings/{string_value}", status_code=204)
async def delete_string(string_value: str):
    h = sha256(string_value.encode("utf-8")).hexdigest()
    if h not in database:
        raise HTTPException(status_code=404, detail="String does not exist in the system")
    del database[h]

    return Response(status_code=204)
