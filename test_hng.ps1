# HNG Stage 1 String Analyzer API Test Script

$BASE_URL = "https://web-production-4160c.up.railway.app"

function Print-Result {
    param (
        $Actual,
        $Expected,
        $Message
    )

    if ($Actual -eq $Expected) {
        Write-Host "✅ PASS $Message (Expected $Expected, Got $Actual)"
    } else {
        Write-Host "❌ FAIL $Message (Expected $Expected, Got $Actual)"
    }
}

Write-Host "=============================="
Write-Host "Running String Analyzer API Tests"
Write-Host "==============================`n"

# Test 1: POST /strings (Success)
$body = @{value="madam"} | ConvertTo-Json
$response = Invoke-RestMethod -Uri "$BASE_URL/strings" -Method POST -Body $body -ContentType "application/json"
Print-Result $response.properties.is_palindrome $true "POST /strings (create new string)"

# Test 2: POST /strings (Duplicate)
try {
    Invoke-RestMethod -Uri "$BASE_URL/strings" -Method POST -Body $body -ContentType "application/json"
} catch {
    $status = $_.Exception.Response.StatusCode.value__
}
Print-Result $status 409 "POST /strings (duplicate)"

# Test 3: POST /strings (Missing value)
$body = @{} | ConvertTo-Json
try {
    Invoke-RestMethod -Uri "$BASE_URL/strings" -Method POST -Body $body -ContentType "application/json"
} catch {
    $status = $_.Exception.Response.StatusCode.value__
}
Print-Result $status 400 "POST /strings (missing value)"

# Test 4: POST /strings (Invalid data type)
$body = @{value=12345} | ConvertTo-Json
try {
    Invoke-RestMethod -Uri "$BASE_URL/strings" -Method POST -Body $body -ContentType "application/json"
} catch {
    $status = $_.Exception.Response.StatusCode.value__
}
Print-Result $status 422 "POST /strings (invalid data type)"

# Test 5: GET /strings/madam (Exists)
$response = Invoke-RestMethod -Uri "$BASE_URL/strings/madam" -Method GET
Print-Result $response.value "madam" "GET /strings/madam (exists)"

# Test 6: GET /strings/notfound (Non-existent)
try {
    Invoke-RestMethod -Uri "$BASE_URL/strings/notfound" -Method GET
} catch {
    $status = $_.Exception.Response.StatusCode.value__
}
Print-Result $status 404 "GET /strings/notfound (non-existent)"

# Test 7: GET /strings with filters
$response = Invoke-RestMethod -Uri "$BASE_URL/strings?is_palindrome=true" -Method GET
Print-Result $response.count 1 "GET /strings with filters"

# Test 8: GET /strings/filter-by-natural-language
try {
    $query = "all single word palindromic strings"
    $response = Invoke-RestMethod -Uri "$BASE_URL/strings/filter-by-natural-language?query=$query" -Method GET
    Print-Result $response.count 1 "GET /strings/filter-by-natural-language"
} catch {
    $status = $_.Exception.Response.StatusCode.value__
    Print-Result $status 200 "GET /strings/filter-by-natural-language"
}

# Test 9: DELETE /strings/madam
$response = Invoke-RestMethod -Uri "$BASE_URL/strings/madam" -Method DELETE
Print-Result $response $null "DELETE /strings/madam"

# Test 10: DELETE /strings/madam again
try {
    Invoke-RestMethod -Uri "$BASE_URL/strings/madam" -Method DELETE
} catch {
    $status = $_.Exception.Response.StatusCode.value__
}
Print-Result $status 404 "DELETE /strings/madam again"

Write-Host "`n=============================="
Write-Host "Tests Complete"
Write-Host "=============================="
