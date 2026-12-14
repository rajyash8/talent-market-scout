from graph import agent
from langgraph.types import Command
from uuid import uuid4

config = {
    "configurable": {
        "thread_id": str(uuid4())
    }
}

result = agent.invoke(
    {
        "user_request": input("Enter hiring request: ")
    },
    config=config
)

while result.get("__interrupt__"):

    for item in result["__interrupt__"]:

        print("\nClarification required:")

        for question in item.value["questions"]:
            print("-", question)

    answer = input("\nYour answers: ")

    result = agent.invoke(
        Command(resume=answer),
        config=config
    )

print("\nSearch plan:")
print(result["search_plan"])

print("\nJobs fetched:", len(result.get("postings", [])))
print("Retries:", result.get("retry_count", 0))
print("Errors:", result.get("errors", []))

for job in result.get("postings", [])[:5]:
    print(job["title"], "-", job["company"])

from pathlib import Path

Path("samples").mkdir(exist_ok=True)

brief = result["brief"]

print("\nFINAL MARKET BRIEF\n")
print(result["markdown_report"])

Path("samples/test_brief.json").write_text(
    brief.model_dump_json(indent=2),
    encoding="utf-8"
)

Path("samples/test_brief.md").write_text(
    result["markdown_report"],
    encoding="utf-8"
)

print("\nReports saved successfully!")
