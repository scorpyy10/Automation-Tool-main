import streamlit as st
import requests
import os
import json
from pathlib import Path

from clmai_extract_term import AIExtract

# Function to get JSON response from API for each file
def send_request_to_api(api_endpoint, config_name, folder_path, term_clause):
    json_response_path = rf'{folder_path}\{term_clause}-jsons'
    os.makedirs(json_response_path, exist_ok=True)
    extractor = AIExtract(folder_path, json_response_path, api_endpoint, config_name, term_clause)
    response, error = extractor.main()
    return response, error

# Main UI
def main():
    st.set_page_config(page_title='Postman-like API UI', layout='wide')
    st.title("Postman-like API Requester")
    
    # API Endpoint input
    api_endpoint = st.text_input("API Endpoint", placeholder="Enter the API endpoint")

    # term, clause or obligation input
    term_clause = st.selectbox(
        "What do you want to extract?",
        ("terms", "clauses", "obligations"),
    )

    # Config Name input
    config_name = st.text_input("Config Name", placeholder="Enter the config name")

    # Folder Path input
    folder_path = st.text_input("Folder Path", placeholder="Enter the folder path containing files")

    # Button to send request
    if st.button("Send Request"):
        if not api_endpoint or not config_name or not folder_path:
            st.warning("Please fill in all fields before sending the request.")
        else:
            if not api_endpoint.startswith('http'):
                st.error('Please fill correct api end-point')
            elif not os.path.isdir(folder_path):
                st.error('Please fill correct folder path')
            else:
                with st.spinner("Sending request to the API..."):
                    responses, error = send_request_to_api(api_endpoint, config_name, folder_path, term_clause)
                    
                    if error:
                        st.error(error)
                    else:
                        st.success("Request sent successfully.")


if __name__ == "__main__":
    main()
