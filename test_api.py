from tools import search_jobs

result = search_jobs.invoke({
    "role": "Software Engineer",
    "location": "usa",
    "pages": 1
})

print("Fetched jobs:", result["fetched_count"])
print("Errors:", result["errors"])

for job in result["jobs"][:5]:
    print("\nTitle:", job["title"])
    print("Company:", job["company"])
    print("Location:", job["location"])
    print("Salary:", job["salary_min"], job["salary_max"])
    print("Currency:", job["salary_currency"])
    print("Period:", job["salary_period"])
    print("URL:", job["url"])
    