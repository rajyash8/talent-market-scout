import uuid
import re
import pandas as pd
import streamlit as st

from langgraph.types import Command
from graph import agent


def show_api_error(error):
    message = str(error)
    st.error(f"Research failed: {type(error).__name__}")
    if "503" in message or "UNAVAILABLE" in message:
        st.info("Gemini is temporarily overloaded. Try again shortly.")
    elif "429" in message or "RESOURCE_EXHAUSTED" in message:
        st.info("API rate limit or quota reached. Wait for the free quota to reset.")
    else:
        st.info("Check the API configuration and try again.")
    # Avoid displaying API keys in the browser.
    message = re.sub(r"AIza[0-9A-Za-z_-]+", "[REDACTED]", message)
    with st.expander("Error details"):
        st.code(message)


# Page configuration
st.set_page_config(
    page_title="Talent Market Scout",
    page_icon="🎯",
    layout="wide"
)


# Custom styling
st.markdown("""
<style>

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
}

[data-testid="stMetric"] {
    border: 1px solid rgba(128,128,128,0.25);
    padding: 18px;
    border-radius: 12px;
}

.stButton > button {
    border-radius: 8px;
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)


# Session state
if "result" not in st.session_state:
    st.session_state.result = None

if "config" not in st.session_state:
    st.session_state.config = None

if "request" not in st.session_state:
    st.session_state.request = ""


# Sidebar
with st.sidebar:

    st.title("🎯 Talent Market Scout")

    st.caption(
        "AI-powered recruitment intelligence"
    )

    st.divider()

    st.subheader("Technology Stack")

    st.markdown("""
    - LangGraph
    - LangChain
    - Google Gemini
    - Jobicy API
    - Pydantic
    - Streamlit
    """)

    st.divider()

    st.subheader("Agent Workflow")

    st.markdown("""
    1. Understand hiring request
    2. Clarify requirements
    3. Plan job search
    4. Retrieve real postings
    5. Analyse market data
    6. Generate market brief
    """)

    st.divider()

    st.caption(
        "Data source: Jobicy remote jobs API"
    )

    st.caption(
        "Developed by Yash Raj"
    )

    if st.button(
        "Start New Research",
        use_container_width=True
    ):

        st.session_state.result = None
        st.session_state.config = None
        st.session_state.request = ""

        st.rerun()


# Main heading
st.title("Talent Market Scout")

st.markdown(
    "Transform hiring requirements into "
    "evidence-based talent market intelligence."
)

st.divider()


# Hiring request
with st.form("hiring_form"):

    hiring_request = st.text_area(
        "Describe your hiring requirements",
        value=st.session_state.request,
        placeholder=(
            "Example: Senior Software Engineer, "
            "USA, Remote, USD"
        ),
        height=110
    )

    submitted = st.form_submit_button(
        "Run Market Research",
        type="primary",
        use_container_width=True
    )


# Start agent
if submitted:

    if not hiring_request.strip():

        st.warning(
            "Please enter a hiring request."
        )

    else:

        st.session_state.request = hiring_request

        st.session_state.config = {
            "configurable": {
                "thread_id": str(uuid.uuid4())
            }
        }

        st.session_state.result = None

        try:

            with st.spinner(
                "Researching the talent market..."
            ):

                st.session_state.result = agent.invoke(
                    {
                        "user_request": hiring_request,
                        "questions": [],
                        "answers": []
                    },
                    config=st.session_state.config
                )

        except Exception as e:

            show_api_error(e)


result = st.session_state.result


# Human-in-the-loop clarification
if result and result.get("__interrupt__"):

    st.divider()

    st.subheader("Clarification Required")

    st.info(
        "The agent needs additional information "
        "before continuing its research."
    )

    questions = []

    for item in result["__interrupt__"]:

        questions.extend(
            item.value.get("questions", [])
        )

    with st.form("clarification_form"):

        answers = []

        for i, question in enumerate(questions):

            answer = st.text_input(
                question,
                key=f"question_{i}"
            )

            answers.append(answer)

        resume = st.form_submit_button(
            "Continue Research",
            type="primary",
            use_container_width=True
        )

    if resume:

        if not all(
            answer.strip() for answer in answers
        ):

            st.warning(
                "Please answer all questions."
            )

        else:

            combined_answer = "\n".join(
                f"{question}: {answer}"
                for question, answer
                in zip(questions, answers)
            )

            try:

                with st.spinner(
                    "Continuing market research..."
                ):

                    st.session_state.result = agent.invoke(
                        Command(
                            resume=combined_answer
                        ),
                        config=st.session_state.config
                    )

                st.rerun()

            except Exception as e:

                show_api_error(e)


# Final dashboard
elif result and result.get("brief"):

    analysis = result["analysis"]
    brief = result["brief"]
    salary = analysis["salary"]

    st.divider()

    st.success(
        "Market research completed."
    )

    if result.get("errors"):

        st.warning(
            "Some research operations failed. "
            "The report contains partial results."
        )

    st.subheader("Market Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Jobs Fetched",
        analysis["fetched_count"]
    )

    col2.metric(
        "Jobs Classified",
        analysis["classified_count"]
    )

    col3.metric(
        "Relevant Postings",
        analysis["relevant_count"]
    )

    median_salary = (
        f"{salary['currency']} "
        f"{salary['median']:,.0f}"
        if salary["available"]
        else "Unavailable"
    )

    col4.metric(
        "Median Annual Salary",
        median_salary
    )

    st.divider()

    st.subheader("Executive Summary")

    st.write(brief.summary)

    st.divider()

    overview, compensation, evidence, report = st.tabs([
        "Market Insights",
        "Compensation",
        "Evidence & Run Notes",
        "Full Report"
    ])


    # Market insights tab
    with overview:

        left, right = st.columns(2)

        with left:

            st.subheader("Top Technical Skills")

            if analysis["top_skills"]:

                skills_df = pd.DataFrame(
                    list(
                        analysis["top_skills"].items()
                    ),
                    columns=["Skill", "Postings"]
                )

                st.bar_chart(
                    skills_df,
                    x="Skill",
                    y="Postings",
                    horizontal=True
                )

            else:

                st.info(
                    "Insufficient skill data."
                )

        with right:

            st.subheader("Top Hiring Employers")

            if analysis["top_employers"]:

                employers_df = pd.DataFrame(
                    list(
                        analysis["top_employers"].items()
                    ),
                    columns=["Employer", "Postings"]
                )

                st.bar_chart(
                    employers_df,
                    x="Employer",
                    y="Postings",
                    horizontal=True
                )

            else:

                st.info(
                    "Insufficient employer data."
                )

        st.divider()

        st.subheader("Key Market Findings")

        for insight in brief.insights:

            with st.container(border=True):

                st.markdown(
                    f"### {insight.category}"
                )

                st.write(insight.finding)

                st.caption(
                    f"Confidence: {insight.confidence}"
                    f" | Evidence: "
                    f"{insight.evidence_count} postings"
                )

        st.subheader("Hiring Outlook")

        with st.container(border=True):

            st.markdown(
                f"### {brief.hiring_outlook.status}"
            )

            st.write(
                brief.hiring_outlook.reason
            )

            st.caption(
                "Tentative assessment based on "
                "sampled job postings."
            )

        st.subheader("Recommendations")

        st.write(
            "**Suggested title:**",
            brief.recommendations.suggested_title
        )

        st.write(
            "**Salary band:**",
            brief.recommendations.salary_band
            or "Insufficient data"
        )

        st.write(
            "**Priority skills:**",
            ", ".join(
                brief.recommendations.top_skills
            ) or "Insufficient data"
        )


    # Compensation tab
    with compensation:

        st.subheader("Salary Intelligence")

        rate = salary.get("disclosure_rate")

        st.metric(
            "Salary Disclosure Rate",
            f"{rate:.2f}%"
            if rate is not None
            else "Unavailable"
        )

        if salary["available"]:

            currency = salary["currency"]

            a, b, c = st.columns(3)

            a.metric(
                "25th Percentile",
                f"{currency} {salary['p25']:,.0f}"
            )

            b.metric(
                "Median",
                f"{currency} {salary['median']:,.0f}"
            )

            c.metric(
                "75th Percentile",
                f"{currency} {salary['p75']:,.0f}"
            )

            salary_df = pd.DataFrame({
                "Benchmark": [
                    "25th Percentile",
                    "Median",
                    "75th Percentile"
                ],
                "Annual Salary": [
                    salary["p25"],
                    salary["median"],
                    salary["p75"]
                ]
            })

            st.bar_chart(
                salary_df,
                x="Benchmark",
                y="Annual Salary"
            )

            st.caption(
                f"Currency: {currency} | "
                f"Salary sample: "
                f"{salary['sample_size']} postings | "
                f"Confidence: {salary['confidence']}"
            )

        else:

            st.info(
                "Insufficient comparable salary data."
            )

        st.caption(
            "Salary ranges are converted to annual "
            "midpoints. Different currencies are "
            "not combined."
        )


    # Evidence tab
    with evidence:

        st.subheader("Source Job Postings")

        relevant_ids = set(
            str(job_id)
            for job_id in analysis["relevant_ids"]
        )

        jobs = [
            {
                "ID": str(job["id"]),
                "Job Title": job["title"],
                "Company": job["company"],
                "Location": job["location"],
                "Source": job["url"]
            }
            for job in result.get("postings", [])
            if str(job["id"]) in relevant_ids
        ]

        if jobs:

            st.dataframe(
                pd.DataFrame(jobs),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Source": st.column_config.LinkColumn(
                        "Job Link",
                        display_text="View Posting"
                    )
                }
            )

        else:

            st.info(
                "No relevant evidence available."
            )

        st.subheader("Research Execution")

        with st.expander(
            "Search Plan",
            expanded=False
        ):

            st.json(
                result["search_plan"].model_dump()
            )

        with st.expander("Clarifying Questions"):

            for question in brief.run_notes.questions:
                st.write("-", question)

            for answer in brief.run_notes.answers:
                st.write("Answer:", answer)

            if not brief.run_notes.questions:
                st.write(
                    "No clarification was required."
                )

        with st.expander("Assumptions and Limitations"):

            for assumption in brief.run_notes.assumptions:
                st.write("-", assumption)

            for limitation in brief.run_notes.limitations:
                st.write("-", limitation)

        with st.expander("Execution Errors"):

            if result.get("errors"):

                for error in result["errors"]:
                    st.write("-", error)

            else:

                st.write("No execution errors.")


    # Full report tab
    with report:

        st.markdown(
            result["markdown_report"]
        )


    # Download reports
    st.divider()

    st.subheader("Download Market Brief")

    d1, d2 = st.columns(2)

    d1.download_button(
        label="Download JSON Report",
        data=brief.model_dump_json(indent=2),
        file_name="talent_market_brief.json",
        mime="application/json",
        use_container_width=True
    )

    d2.download_button(
        label="Download Markdown Report",
        data=result["markdown_report"],
        file_name="talent_market_brief.md",
        mime="text/markdown",
        use_container_width=True
    )


# Footer
st.divider()

st.caption(
    "Talent Market Scout | "
    "AI Enablement Engineering Project | "
    "Developed by Yash Raj"
)