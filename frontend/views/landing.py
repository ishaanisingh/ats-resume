import streamlit as st


def render():
    st.markdown("""
<div class="hero">
<div class="hero-copy">
<h1>Beat the bots.<br>Get <mark>shortlisted!</mark></h1>
<p>A robot might read your résumé before a human does.
Let's make sure it likes what it sees.</p>
</div>
<div class="paper" aria-hidden="true">
<div class="scan"></div>
<small>EXAMPLE SCAN 👀</small>
<div class="line" style="width:60%;height:14px"></div>
<div class="line" style="width:85%"></div>
<div class="line hit" style="width:70%"></div>
<div class="line" style="width:92%"></div>
<div class="line" style="width:55%"></div>
<div class="line hit" style="width:80%"></div>
<div class="line" style="width:66%"></div>
<div class="stamp">NAILED IT!</div>
</div>
</div>
""", unsafe_allow_html=True)

    col, _ = st.columns([1, 2])
    with col:
        if st.button("🚀 Roast my résumé", use_container_width=True, type="primary"):
            st.session_state.current_view = 'scorer'
            st.rerun()

    st.markdown("---")
    st.markdown("## Three moves. Zero guesswork.")
    st.markdown("""
<div class="steps">
<div class="step"><i>📤</i><b>Toss it in</b><span>Upload a PDF, DOC or DOCX. Paste a job description to compare against it.</span></div>
<div class="step"><i>🤖</i><b>Meet your robot reader</b><span>Scores for formatting, keywords, content, skill proof and ATS compatibility.</span></div>
<div class="step"><i>🛠️</i><b>Glow it up</b><span>Action items sorted by urgency, so you know where to start.</span></div>
</div>
""", unsafe_allow_html=True)

    st.caption("Your résumé text is processed using Groq's AI service, and results are saved "
               "to your account. You can delete them from History.")
