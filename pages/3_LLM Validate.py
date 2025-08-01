import streamlit as st
import pandas as pd
import json
import streamlit.components.v1 as components
from validator import Validator

def main():
    # Streamlit app
    st.set_page_config(page_title='LLM Validate',layout='wide')
    st.title('LLM Validate')

    # term, clause or obligation input
    term_clause = st.selectbox(
        "What do you want to validate?",
        ("terms", "clauses", "obligations"),
    )

    file_path = st.text_input("Enter file path to validate JSON file:")
    uploaded_json_file = None
    if st.button("Validate"):
        if file_path:
            if not file_path.endswith('.json'):
                st.error('Please fill correct json file path')
            else:
                validator = Validator(term_clause)
                with st.spinner("Validation process is going on..."):               
                    updated_json_data, error = validator.process_json_file(file_path)
                    if error:
                        st.error(error)
                        
                if updated_json_data:  
                    st.success("Validated successfully")
            
            
if __name__ == "__main__":
    main()