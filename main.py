from fastapi import FastAPI, HTTPException, Query
from datetime import datetime
from pydantic import BaseModel
from typing import Dict, List, Optional
from hashlib import sha256


app = FastAPI(title = "String Analyzer API")

database = {}

class StringInput(BaseModel):
    value: str

def analyze_string(value: str) -> Dict:
    value_clean = value.strip()
    lower_value = value_clean.lower()

    char_freq = {}
    for char in value_clean:
        char_freq[char] = char_freq.get(char, 0) + 1

    hash_value = sha256(value_clean.encode()).hexdigest()

    return {
        "length": len(value_clean),
        "is_palindrome": lower_value == lower_value[::-1],
        "unique_characters": len(set(value_clean)),
        "word_count": len(value_clean.split()),
        "sha256_hash": hash_value,
        "character_frequency_map": char_freq
    }

@app.post("/strings", status_code=201)
def create_string(data: StringInput):
    if not data.value or not isinstance(data.value, str):
        raise HTTPException(status_code=400, detail="Invalid request body or missing 'value' field")

    hash_value = sha256(data.value.encode()).hexdigest()
    if hash_value in database:
        raise HTTPException(status_code=409, detail="String already exists in the system")

    properties = analyze_string(data.value)
    entry = {
        "id": properties["sha256_hash"],
        "value": data.value,
        "properties": properties,
        "created_at": datetime.utcnow().isoformat() + "Z"
    }

    database[hash_value] = entry
    return entry

@app.get("/strings/{string_value}")
def get_string(string_value: str):
    hash_value = sha256(string_value.encode()).hexdigest()
    if hash_value not in database:
        raise HTTPException(status_code=404, detail="String does not exist in the system")
    return database[hash_value]

@app.get("/strings")
def get_all_strings(
    is_palindrome: Optional[bool] = None,
    min_length: Optional[int] = None,
    max_length: Optional[int] = None,
    word_count: Optional[int] = None,
    contains_character: Optional[str] = None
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
    if contains_character:
        results = [r for r in results if contains_character in r["value"]]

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

@app.delete("/strings/{string_value}", status_code=204)
def delete_string(string_value: str):
    hash_value = sha256(string_value.encode()).hexdigest()
    if hash_value not in database:
        raise HTTPException(status_code=404, detail="String does not exist in the system")
    del database[hash_value]
    return


@app.get("/strings/filter-by-natural-language")
def natural_language_filter(query: str = Query(..., description="Natural language query like 'all single word palindromic strings'")):
    """
    This endpoint interprets natural language queries and returns matching strings.
    Example queries:
    - 'all single word palindromic strings'
    - 'strings longer than 10 characters'
    - 'palindromic strings that contain the first vowel'
    - 'strings containing the letter z'
    """

    if not query or not isinstance(query, str):
        raise HTTPException(status_code=400, detail="Invalid or missing query parameter")

    parsed_filters = {
        "is_palindrome": None,
        "min_length": None,
        "max_length": None,
        "word_count": None,
        "contains_character": None
    }

    q = query.lower()

    if "palindromic" in q or "palindrome" in q:
        parsed_filters["is_palindrome"] = True

    if "single word" in q or "one word" in q:
        parsed_filters["word_count"] = 1

    if "longer than" in q:
        try:
            length = int(q.split("longer than")[1].split()[0])
            parsed_filters["min_length"] = length + 1
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to parse 'longer than' value")

    if "shorter than" in q:
        try:
            length = int(q.split("shorter than")[1].split()[0])
            parsed_filters["max_length"] = length - 1
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to parse 'shorter than' value")

    if "contain" in q or "containing" in q:
        try:
            words = q.split()
            for i, w in enumerate(words):
                if w.startswith("contain"):
                    parsed_filters["contains_character"] = words[i + 1][0]  # get the first character
                    break
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to parse contained character")

    results = list(database.values())

    if parsed_filters["is_palindrome"] is not None:
        results = [r for r in results if r["properties"]["is_palindrome"] == parsed_filters["is_palindrome"]]
    if parsed_filters["min_length"] is not None:
        results = [r for r in results if r["properties"]["length"] >= parsed_filters["min_length"]]
    if parsed_filters["max_length"] is not None:
        results = [r for r in results if r["properties"]["length"] <= parsed_filters["max_length"]]
    if parsed_filters["word_count"] is not None:
        results = [r for r in results if r["properties"]["word_count"] == parsed_filters["word_count"]]
    if parsed_filters["contains_character"]:
        results = [r for r in results if parsed_filters["contains_character"] in r["value"].lower()]

    if not any(parsed_filters.values()):
        raise HTTPException(status_code=400, detail="Unable to parse natural language query")

    return {
        "data": results,
        "count": len(results),
        "interpreted_query": {
            "original": query,
            "parsed_filters": {k: v for k, v in parsed_filters.items() if v is not None}
        }
    }
