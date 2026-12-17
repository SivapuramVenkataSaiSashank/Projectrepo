from datetime import date
from uuid import uuid4

import streamlit as st

from intelligence import Feedback
from live import submit, workspace


st.set_page_config(page_title="QuickBite feedback", page_icon="💬")
st.caption("QUICKBITE  /  CUSTOMER FEEDBACK")
st.title("How was your order?")
st.write("Share your experience in English, Hindi, Telugu or a mix of languages.")
st.caption("Feedback is processed by AI services. Leave out contact and payment details.")
if "reference" not in st.session_state:
    st.session_state.reference = uuid4().hex
if "receipt" in st.session_state:
    st.success("Feedback received. Reference " + st.session_state.receipt)
    if st.button("Share another experience"):
        del st.session_state.receipt
        st.rerun()
else:
    with st.form("review"):
        stars = st.radio("Rate your experience", [1, 2, 3, 4, 5], index=None, horizontal=True)
        message = st.text_area("What happened?", max_chars=3000)
        if st.form_submit_button("Send feedback", type="primary"):
            if stars is None or len(message.strip()) < 3:
                st.error("Choose a rating and enter at least three characters.")
            else:
                record = Feedback(id=st.session_state.reference, text=message.strip(),
                                  rating=stars, source="Customer form", date=date.today())
                submit(workspace(), record)
                st.session_state.receipt = record.id
                st.session_state.reference = uuid4().hex
                st.rerun()
