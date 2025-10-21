String Analyzer API — Backend Wizards Stage 1

OVERVIEW
The String Analyzer API is a RESTful backend service built with FastAPI that analyzes input strings and computes their properties.
It allows you to:
- Create and analyze strings
- Retrieve analyzed strings
- Filter results using query parameters or natural language
- Delete stored strings

This API was developed as part of the HNG Backend Wizards Stage 1 Task.


FEATURES
For each analyzed string, the service computes and stores:
- length → total number of characters
- is_palindrome → `true` if string reads the same backward (case-insensitive)
- unique_characters → count of distinct characters
- word_count → number of words in the string
- sha256_hash → unique hash identifier for the string
- character_frequency_map → mapping of each character and its occurrence count

It also supports:
- Natural language filtering, e.g.
  “all single word palindromic strings”
  “strings longer than 10 characters”
- Dynamic filtering using query parameters (`is_palindrome`, `min_length`, etc.)


TECH STACK
- Language: Python 3.10+
- Framework: FastAPI
- Server: Uvicorn
- Hashing: hashlib (SHA-256)
- Storage: In-memory dictionary (for demonstration)


SETUP AND INSTALLATION
1. Clone this repository
```bash
git clone https://github.com/<your-username>/string-analyzer-api.git
cd string-analyzer-api
```

2. Create and activate a virtual environment
Windows:
```bash
python -m venv venv
venv\Scripts\activate
```
Mac/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```
3. Install dependencies
```bash
pip install -r requirements.txt
```
4. Running the Application Locally
After installing dependencies, run the FastAPI server using:
```bash
uvicorn main:app --reload
```
5. Visit your local server:
[http://127.0.0.1:8000](http://127.0.0.1:8000)
6. Interactive API documentation:
[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)


API ENDPOINTS
- POST /strings — Create & Analyze a String
Request:
```json
{
  "value": "madam"
}
```

Response (201 Created):
```json
{
  "id": "abc123...",
  "value": "madam",
  "properties": {
    "length": 5,
    "is_palindrome": true,
    "unique_characters": 3,
    "word_count": 1,
    "sha256_hash": "abcdef123...",
    "character_frequency_map": {
      "m": 2,
      "a": 2,
      "d": 1
    }
  },
  "created_at": "2025-10-15T10:00:00Z"
}
```

- GET /strings — Retrieve All Strings
Supports query filters:
```
GET /strings?is_palindrome=true&min_length=3&word_count=1
```

Returns all strings that match filter criteria.

- GET /strings/{string_value} — Retrieve a Specific String
Fetches a string and its computed properties.

- GET /strings/filter-by-natural-language — Natural Language Filter
Filters strings using plain English queries:
```
GET /strings/filter-by-natural-language?query=all single word palindromic strings
```

Response:
```json
{
  "data": [...],
  "count": 2,
  "interpreted_query": {
    "original": "all single word palindromic strings",
    "parsed_filters": {
      "word_count": 1,
      "is_palindrome": true
    }
  }
}
```

- DELETE /strings/{string_value} — Delete a String

Deletes a previously analyzed string.

EXAMPLE USAGE
You can test the API using:
Swagger UI: http://127.0.0.1:8000/docs
- cURL:

  ```bash
  curl -X POST "http://127.0.0.1:8000/strings" -H "Content-Type: application/json" -d "{\"value\": \"hello world\"}"
  ```
- Postman or Thunder Client

ENVIRONMENT VARIABLES
No environment variables are required for this project.
All configurations are handled within the application.

DEPENDENCIES
All dependencies are listed in `requirements.txt`, typically including:
```
fastapi
uvicorn
pydantic
hashlib
```

Install them with:
```bash
pip install -r requirements.txt
```

DEPLOYMENT GUIDE(RAILWAY)
- Initialize Git (if not done already)
```bash
git init
git add .
git commit -m "Initial commit for String Analyzer API"
```
- Create a new Railway project
Go to https://railway.app
Click New Project → Deploy from GitHub repo
Connect your repo and deploy
- Set your start command (Railway autodetects FastAPI):
```
uvicorn main:app --host 0.0.0.0 --port $PORT
```


Name: Anita Olang
Email: anitaolang005@gmail.com
Stack: Python / FastAPI

This project is open-source and available under the MIT License.
