import streamlit as st
import pandas as pd
import json
import streamlit.components.v1 as components
import time
import os
from bs4 import BeautifulSoup

from batch_contract_executor import BatchContractExecutor


# Convert JSON data to DataFrame
def json_to_dataframe(json_data, term_clause):
    data = []
    for contract in json_data[term_clause]:
        for contract_name, contract_info in contract.items():
            row = {"Contract Name": contract_name}
            for q in contract_info["questions"]:
                for question, details in q.items():
                    if question not in row:
                        row[question] = []
                    term_values = [answer["value"] for answer in details["answers"]]
                row[question] = term_values
            data.append(row)
    return pd.DataFrame(data)

import pandas as pd

# def json_to_dataframe(json_data, term_clause):
#     data = []

#     # Iterate through each contract or obligation under the given term_clause
#     for contract in json_data[term_clause]:
#         for contract_name, contract_info in contract.items():
#             row = {"Contract Name": contract_name}

#             # Create a dictionary to hold combined answers for each question
#             combined_questions = {}

#             # Iterate through the questions in the contract
#             for q in contract_info["questions"]:
#                 for question, details in q.items():

#                     # If the question already exists, extend the existing answers
#                     if question in combined_questions:
#                         combined_questions[question]["answers"].extend(details["answers"])
#                     else:
#                         combined_questions[question] = details

#             # Add each combined question and its answers to the row
#             for question, details in combined_questions.items():
#                 # Collect all answer values into a single list
#                 term_values = [answer["value"] for answer in details["answers"]]

#                 # Combine values into a single cell with separator
#                 combined_values = "; ".join(term_values)
#                 row[question] = combined_values

#             # Append the row to the data list
#             data.append(row)

#     # Convert the list of dictionaries into a DataFrame and return
#     return pd.DataFrame(data)


def remove_html_tags(text):
    soup = BeautifulSoup(text, "html.parser")
    return soup.get_text()

# Convert DataFrame to HTML with dropdowns and styling
def dataframe_to_html_with_dropdowns(df):
    # Basic styling for table
    style = """
    <style>
    table {
        width: 100%;
        border-collapse: collapse;
        background-color: #f9f9f9;
    }
    th, td {
        min-width: 200px;
        border: 1px solid #ddd;
        padding: 8px;
        text-align: left;
    }
    th {
        background-color: #4CAF50;
        color: white;
        position: sticky;
        top: 0;
        z-index: 1;
    }
    tr:nth-child(even) {
        background-color: #f2f2f2;
    }
    tr:hover {
        background-color: #ddd;
    }
    select {
        width: 90%;
        padding: 5px;
        border: 1px solid #ccc;
        border-radius: 4px;
        background-color: white;
    }
    .missing-data {
        background-color: cyan;
        color: white;
    }
    </style>
    """
    
    # HTML structure
    html = style
    html += '<table id="dataframe">'
    html += '<thead><tr>' + ''.join(
    f'<th class="headcol" title="{col}">{col[:100]}...</th>' if len(col) > 100 else f'<th class="headcol" title="{col}">{col}</th>'
    for col in df.columns
    ) + '</tr></thead>'
    html += '<tbody>'
    
    for index, row in df.iterrows():
        html += '<tr>'
        for col in df.columns:
            cell_value = row[col]
            if isinstance(cell_value, list):
                # Create dropdown options with hover tooltip
                # dropdown_options = ''.join(
                #     f'<option value="{term}" title="{term}">{term[:50]}...</option>' if len(term) > 50 else f'<option value="{term}" title="{term}">{term}</option>'
                #     for term in cell_value
                # )
                dropdown_options = ''.join(
                f'<option value="{remove_html_tags(term)}" title="{remove_html_tags(term)}">{remove_html_tags(term)[:50]}...</option>' if len(remove_html_tags(term)) > 50 
                else f'<option value="{remove_html_tags(term)}" title="{remove_html_tags(term)}">{remove_html_tags(term)}</option>'
                for term in cell_value
                )
                html += f'<td><select>{dropdown_options}</select></td>'
            elif pd.isna(cell_value):
                html += f'<td class="missing-data">Missing</td>'
            else:
                # Ensure cell_value is a string for length check and truncate if necessary
                cell_value_str = str(cell_value)
                displayed_value = cell_value_str if len(cell_value_str) <= 100 else cell_value_str[:100] + '...'
                html += f'<td title="{cell_value_str}">{displayed_value}</td>'
        html += '</tr>'
    html += '</tbody></table>'
    
    return html


def display_legend():
    style = """
    <style>
    .legend-box {
        border: 1px solid #ddd;
        padding: 10px;
        margin-bottom: 10px;
        display: inline-block;
        background-color: #f9f9f9;
        font-family: Arial, sans-serif;
    }
    .legend-title {
        font-weight: bold;
        margin-bottom: 5px;
        display: block;
    }
    .legend-item {
        display: flex;
        align-items: center;
        margin-bottom: 5px;
    }
    .legend-color-box {
        width: 20px;
        height: 20px;
        margin-right: 10px;
        border: 1px solid #000;
    }
    .missing {
        background-color: cyan;
    }
    </style>
    """
    
    
    # HTML structure for the legend in a box
    legend = """
    <div class="legend-box">
        <span class="legend-title">Legend</span>
        <div class="legend-item">
            <span class="legend-color-box missing"></span> Missing Value
        </div>
    </div>
    """
    html = style + legend
    return html


# Merge json files
def merge_json_files(folder_path, term_clause):
    output_file = r'{}\merged_output_{}.json'.format(folder_path,term_clause)
    executor = BatchContractExecutor(folder_path, output_file, term_clause)
    error = executor.process_json_files()
    return output_file, error


def main():
    # Streamlit app
    st.set_page_config(page_title='Data Insight',layout='wide')
    st.title('Data Insight')
    
    # term, clause or obligation input
    term_clause = st.selectbox(
        "What do you want to merge?",
        ("terms", "clauses", "obligations"),
    )

    folder_path = st.text_input("Enter folder path to merge JSON files:")
    uploaded_json_file = None
    if st.button("Merge JSON Files"):
        if folder_path :
            if not os.path.isdir(folder_path):
                st.error('Please fill correct folder path')
            else:
                uploaded_json_file, error = merge_json_files(folder_path, term_clause)
                    
                if error:
                    st.error(error)
                else:
                    with st.empty():
                        for seconds in range(3):
                            st.success("JSON files merged successfully.")
                            time.sleep(0.5)
                        st.empty()
 
    if uploaded_json_file:
        try:
            with open(uploaded_json_file, 'r') as file:
                json_data = json.load(file)

            # Load the data into a DataFrame
            df = json_to_dataframe(json_data, term_clause)

            html_legend = display_legend()
            components.html(html_legend)

            # Display DataFrame with interactive dropdowns and styling
            html_table = dataframe_to_html_with_dropdowns(df)
            components.html(html_table, height=min(df.shape[0]*1000,500), scrolling=True)
        except:
            st.warning('Uploaded JSON file does not follow the required structure. Please correct the structure and try again', icon="⚠️")

if __name__ == "__main__":
    main()