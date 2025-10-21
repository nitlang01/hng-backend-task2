from fastapi import FastAPI, HTTPException, Query, Body, Response
from pydantic import BaseModel
from typing import Optional, Dict, Any
from hashlib import sha256
from datetime import datetime, timezone
import re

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

# Helper to build record
def make_record(value: str) -> Dict[str, Any]:
    props = analyze_string(value)
    created_at = datetime.now(timezone.utc).isoformat()
    return {
        "id": props["sha256_hash"],
        "value": value,
        "properties": props,
        "created_at": created_at
    }


@app.post("/strings", status_code=201)
async def create_string(payload: dict = Body(...)):
    """
    Accept raw JSON body, verify 'value' exists and is string.
    - Missing 'value' -> 400
    - value not a string -> 422
    - duplicate -> 409
    - success -> 201 with created record
    """

    if not isinstance(payload, dict):
  
        raise HTTPException(status_code=422, detail="Invalid request body")

 
    if "value" not in payload:
        raise HTTPException(status_code=400, detail="Missing 'value' field")

    value = payload["value"]


    if not isinstance(value, str):
        raise HTTPException(status_code=422, detail="'value' must be a string")

    cleaned = value.strip()
    if cleaned == "":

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

def parse_nl_query(query: str):
    """
    Parses a simple natural language query into filters.
    Example: "all single word palindromic strings"
    """
    parsed = {}

    query = query.lower()

    if "palindrome" in query or "palindromic" in query:
        parsed["is_palindrome"] = True

    if "longer than" in query:
        match = re.search(r"longer than (\d+)", query)
        if match:
            parsed["min_length"] = int(match.group(1))

    if "shorter than" in query:
        match = re.search(r"shorter than (\d+)", query)
        if match:
            parsed["max_length"] = int(match.group(1))

    if "word" in query:
        match = re.search(r"(\d+)\s*word", query)
        if match:
            parsed["word_count"] = int(match.group(1))

    if "containing" in query:
        match = re.search(r"containing\s+([a-z])", query)
        if match:
            parsed["contains_character"] = match.group(1)

    if not parsed:
        raise ValueError("No recognizable filters found")

    return parsed


@app.get("/strings/filter-by-natural-language")
async def filter_by_natural_language(query: str = Query(..., min_length=1)):
    try:
        parsed = parse_nl_query(query)
    except ValueError:
        raise HTTPException(status_code=400, detail="Unable to parse natural language query")

    if not parsed:
        raise HTTPException(status_code=400, detail="Unable to parse natural language query")

   
    results = list(database.values())

    if "is_palindrome" in parsed:
        results = [r for r in results if r["properties"]["is_palindrome"] == parsed["is_palindrome"]]
    if "min_length" in parsed:
        results = [r for r in results if r["properties"]["length"] >= parsed["min_length"]]
    if "max_length" in parsed:
        results = [r for r in results if r["properties"]["length"] <= parsed["max_length"]]
    if "word_count" in parsed:
        results = [r for r in results if r["properties"]["word_count"] == parsed["word_count"]]
    if "contains_character" in parsed:
        ch = parsed["contains_character"]
        results = [r for r in results if ch in r["value"].lower()]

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
