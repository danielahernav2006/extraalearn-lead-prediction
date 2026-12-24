"""ExtraaLearn lead-scoring interface."""
import os

import requests
import streamlit as st

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:7860").rstrip("/")

st.set_page_config(page_title="ExtraaLearn | Lead Scoring", page_icon="🎓", layout="centered")

st.markdown(
    """
    <style>
      .block-container {max-width: 820px; padding-top: 4.5rem;}
      .brand {border-left: 6px solid #1b7f79; padding-left: 14px; margin-bottom: 1.2rem;}
      .brand h1 {margin: 0; padding: 0; font-size: 1.9rem;}
      .brand p {margin: 0; opacity: .7;}
    </style>
    <div class="brand"><h1>ExtraaLearn</h1><p>Lead scoring for the enrolment team</p></div>
    """,
    unsafe_allow_html=True,
)

ACTIONS = {
    "High": "Contact first. Assign to an enrolment advisor and follow up quickly.",
    "Medium": "Worth pursuing. Send programme material and schedule a follow-up.",
    "Low": "Keep in automated nurturing. Review again if engagement changes.",
}

with st.form("lead"):
    st.subheader("Lead profile")
    left, right = st.columns(2)
    age = left.number_input("Age", min_value=16, max_value=100, value=35, step=1)
    occupation = right.selectbox("Current occupation", ["Professional", "Unemployed", "Student"])
    first_interaction = left.selectbox("First interaction", ["Website", "Mobile App"])
    profile_completed = right.selectbox(
        "Profile completed", ["Low", "Medium", "High"], index=1,
        help="Low: 0-50%. Medium: 50-75%. High: 75-100%.")

    st.subheader("Engagement")
    left, right = st.columns(2)
    visits = left.number_input("Website visits", min_value=0, max_value=1000, value=3, step=1)
    seconds = right.number_input("Time on website (seconds)", min_value=0, max_value=86400, value=400, step=50)
    pages = left.number_input("Page views per visit", min_value=0.0, max_value=500.0, value=3.0, step=0.5)
    last_activity = right.selectbox("Last activity", ["Email Activity", "Phone Activity", "Website Activity"])

    st.subheader("How did the lead hear about us?")
    a, b, c = st.columns(3)
    newspaper = a.checkbox("Newspaper ad")
    magazine = b.checkbox("Magazine ad")
    digital = c.checkbox("Digital media ad")
    education = a.checkbox("Educational channels")
    referral = b.checkbox("Referral")

    submitted = st.form_submit_button("Score this lead", type="primary", use_container_width=True)


def yes_no(flag):
    return "Yes" if flag else "No"


if submitted:
    lead = {
        "age": int(age), "current_occupation": occupation, "first_interaction": first_interaction,
        "profile_completed": profile_completed, "website_visits": int(visits),
        "time_spent_on_website": int(seconds), "page_views_per_visit": float(pages),
        "last_activity": last_activity, "print_media_type1": yes_no(newspaper),
        "print_media_type2": yes_no(magazine), "digital_media": yes_no(digital),
        "educational_channels": yes_no(education), "referral": yes_no(referral),
    }
    try:
        with st.spinner("Scoring..."):
            response = requests.post(f"{BACKEND_URL}/predict", json=lead, timeout=15)
        body = response.json()
    except requests.exceptions.ConnectionError:
        st.error("The scoring service cannot be reached. Check that the backend is running.")
    except requests.exceptions.Timeout:
        st.error("The scoring service took too long to answer. Please try again.")
    except (requests.exceptions.RequestException, ValueError):
        st.error("The scoring service returned an unreadable answer.")
    else:
        if response.status_code == 200:
            probability = body["conversion_probability"]
            level = body["priority"]
            st.divider()
            first, second, third = st.columns(3)
            first.metric("Conversion probability", f"{probability:.0%}")
            second.metric("Priority", level)
            third.metric("Model decision", "Follow up" if body["prediction"] else "Nurture")
            st.progress(probability)
            box = {"High": st.success, "Medium": st.warning, "Low": st.info}[level]
            box(f"**Recommended action:** {ACTIONS[level]}")
            for message in body["warnings"]:
                st.warning(f"Unusual input: {message}. Treat this score with caution.")
            st.caption("A score supports the advisor's judgement. It is an estimate, not a guarantee.")
        else:
            problem = body.get("error", {})
            st.error(problem.get("message", "The request was rejected."))
            for item in problem.get("details", []):
                st.write(f"- **{item['field']}**: {item['issue']}")
