# Talent Market Scout — Technical Write-Up

**Author:** Yash Raj

## 1. Architecture

Talent Market Scout is an AI-powered recruitment intelligence agent built using Python, LangGraph, LangChain, Google Gemini and the Jobicy API.

The workflow uses a typed StateGraph with dedicated nodes for requirement extraction, clarification, search planning, job retrieval, batch analysis and report generation. Conditional edges manage clarification and search retries.

The Jobicy API is exposed as a LangChain tool bound to the language model. Retrieved postings are deduplicated and analysed for relevance, technical skills and compensation. Salary statistics are calculated programmatically using Pandas, while Pydantic ensures structured JSON and Markdown outputs.

A Streamlit dashboard provides an interactive interface for market research, evidence exploration and report downloads.

## 2. Human-in-the-Loop

When a hiring request is ambiguous, the agent identifies missing information and asks targeted clarification questions.

LangGraph's `interrupt()` pauses execution, while an in-memory checkpointer preserves the agent's state. User responses are passed through `Command(resume=...)` to continue the same workflow.

This functionality was successfully tested with an ambiguous engineering hiring request, resulting in 42 relevant job postings after clarification.

## 3. Failure Modes and Design Trade-offs

During development, I encountered Gemini API rate limits and temporary service-unavailable errors. To improve reliability, I implemented rate limiting, bounded retries and batch-level failure handling.

Missing or invalid salary records are excluded from compensation calculations. Different currencies are kept separate, and skills are normalized to reduce duplicate counting.

Jobicy primarily covers remote opportunities, so the results represent sampled hiring activity rather than the entire labour market. Hiring outlook is presented as a tentative assessment rather than a definitive prediction.

## 4. What's Next

Future improvements include relevance-based search retries, additional job data providers, stronger evidence validation, parallel batch processing using LangGraph's Send API, fallback language models and persistent research memory.

The current implementation prioritizes explainability, structured outputs, interactive clarification and practical failure handling while maintaining minimal operating costs.