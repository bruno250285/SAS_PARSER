import streamlit as st
import json
from src.parser.sas_splitter import SasSplitter

st.title("SAS Parser Tool")

uploaded_files = st.file_uploader(
    "Upload SAS files",
    type=["sas"],
    accept_multiple_files=True
)

if uploaded_files:

    splitter = SasSplitter()
    output = []

    # sørg for vi altid arbejder med en liste
    if not isinstance(uploaded_files, list):
        uploaded_files = [uploaded_files]

    for uploaded_file in uploaded_files:

        sas_code = uploaded_file.read().decode("utf-8")

        blocks = splitter.split(sas_code, uploaded_file.name)

        for i, block in enumerate(blocks, 1):
            output.append({
                "step": i,
                "source_file": block.source_file,
                "type": block.step_type,
                "text": block.raw_text
            })

    st.subheader("Parsed Steps")
    st.json(output)

    st.download_button(
        "Download JSON",
        json.dumps(output, indent=4),
        file_name="parsed_steps.json"
    )
