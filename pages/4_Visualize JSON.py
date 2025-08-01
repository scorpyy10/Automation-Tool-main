import streamlit as st
import pandas as pd
import json
import streamlit.components.v1 as components
from bs4 import BeautifulSoup

def json_to_dataframe(json_data, term_clause):
    data = []
    # Loop through the terms
    for contract in json_data[term_clause]:
        for contract_name, contract_info in contract.items():
            row = {"Contract Name": contract_name}
            # Loop through the questions
            for q in contract_info["questions"]:
                for question, details in q.items():
                    if question not in row:
                        row[question] = []
                    # Extract term_value, is_correct, and confidence_score for each answer
                    term_values = []
                    for answer in details["answers"]:
                        term_value = answer["value"]
                        is_correct = answer.get("is_correct", False)
                        confidence_score = answer.get("confidence", "NA")
                        term_values.append((term_value, is_correct, confidence_score))
                    row[question] = term_values
            data.append(row)
    return pd.DataFrame(data)

def dataframe_to_html_with_dropdowns(df):
    # Basic styling for the table
    style = """
    <style>
    table {
        width: 150%;
        table-layout: auto;
        border-collapse: collapse;
        background-color: #f4f4f4;
    }
    th, td {
        min-width: 200px;
        border: 1px solid #ddd;
        padding: 8px;
    }
    th {
        background-color: #4CAF50;
        color: white;
    }
    tr:nth-child(even) {
        background-color: #f2f2f2;
    }
    tr:hover {
        background-color: #ddd;
    }
    select {
        width: 100%;
        padding: 5px;
        border: 1px solid #ccc;
        border-radius: 4px;
    }
    .missing-data {
        background-color: aqua;
    }
    .incorrect-data {
        background-color: red;
    }
    .correct-data {
        background-color: green;
        color: white;
    }
    .headcol {
        position: sticky;
        top: 0;
        overflow-y: auto;
    }
    </style>
    """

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
                dropdown_options = ''
                any_correct = False  # Track if any value is correct
                
                # Loop through term_value, is_correct, and confidence_score for each answer
                for term_value, is_correct, confidence_score in cell_value:
                    status = 'c' if is_correct else 'ic'
                    dropdown_options += f'<option value="{remove_html_tags(term_value)}" title="{remove_html_tags(term_value)}">{remove_html_tags(term_value[:50])}... (Confidence: {round(confidence_score,2)}, Status: {status})</option>' if len(term_value) > 50 else f'<option value="{remove_html_tags(term_value)}" title="{remove_html_tags(term_value)}">{remove_html_tags(term_value)} (Confidence: {round(confidence_score,2)}, Status: {status})</option>'
                    if is_correct:
                        any_correct = True  # If any is_correct is True, mark the cell as correct
                
                # Apply class based on whether any value is correct
                cell_class = 'class="correct-data"' if any_correct else 'class="incorrect-data"'

                # Create the dropdown with colored cell
                html += f'<td {cell_class}><select>{dropdown_options}</select></td>'
            elif pd.isna(cell_value) or pd.isnull(cell_value):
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
    .correct {
        background-color: green;
        border: 1px solid black;  /* Add a border to make white visible */
    }
    .missing {
        background-color: cyan;
    }
    .incorrect {
        background-color: red;
    }
    </style>
    """
    
    
    # HTML structure for the legend in a box
    legend = """
    <div class="legend-box">
        <span class="legend-title">Legend</span>
        <div class="legend-item">
            <span class="legend-color-box correct"></span> Correct Value
        </div>
        <div class="legend-item">
            <span class="legend-color-box missing"></span> Missing Value
        </div>
        <div class="legend-item">
            <span class="legend-color-box incorrect"></span> Incorrect Value
        </div>
    </div>
    """
    html = style + legend
    return html

def overall_accuracy(df):
    num_contracts = df.shape[0]
    num_questions = df.shape[1]-1
    num_correct_ans = 0
    num_incorrect_ans = 0

    for index, row in df.iterrows():
        for col in df.columns:
            cell_value = row[col]
            

            if isinstance(cell_value, list):
                any_correct = False  # Track if any value is correct
                
                # Loop through term_value, is_correct, and confidence_score for each answer
                for term_value, is_correct, confidence_score in cell_value:
                    if is_correct:
                        any_correct = True 
                        break

                    if is_correct == False:
                        any_correct = False

                if any_correct:
                    num_correct_ans+=1

                if any_correct == False:
                    num_incorrect_ans+=1

    total_cell = num_contracts*num_questions
    missing_value = total_cell-(num_correct_ans+num_incorrect_ans)
    accuracy = ((num_correct_ans+missing_value)/total_cell)*100
    return round(accuracy,2)

def question_wise_accuracy(df):
    num_correct_ans_across_contracts = {col: 0 for col in df.columns if col != "Contract Name"}
    num_incorrect_ans_across_contracts = {col: 0 for col in df.columns if col != "Contract Name"}

    for index, row in df.iterrows():
        for col in df.columns:
            if col == "Contract Name":
                continue  # Skip the contract name column
            
            cell_value = row[col]
            
            if isinstance(cell_value, list):
                any_correct = False  # Track if any value is correct
                
                # Loop through term_value, is_correct, and confidence_score for each answer
                for term_value, is_correct, confidence_score in cell_value:
                    if is_correct:
                        any_correct = True 
                        break

                    if is_correct == False:
                        any_correct = False

                if any_correct:
                    num_correct_ans_across_contracts[col] +=1

                if any_correct == False:
                    num_incorrect_ans_across_contracts[col]+=1

    question_wise_accuracy = {question: ((num_correct_ans_across_contracts[question] + (df.shape[0]-num_incorrect_ans_across_contracts[question]-num_correct_ans_across_contracts[question]))/df.shape[0] * 100)
                              for question in num_correct_ans_across_contracts}
    
    return question_wise_accuracy

def remove_html_tags(text):
    soup = BeautifulSoup(text, "html.parser")
    return soup.get_text()

def main():
    # Streamlit app
    st.set_page_config(page_title='Data Insight', layout='wide')
    st.title('Data Insight')

        # term, clause or obligation input
    term_clause = st.selectbox(
        "What do you want to visualize?",
        ("terms", "clauses", "obligations"),
    )

    uploaded_json_file = st.file_uploader("Choose a JSON file", type=["json"])
    if uploaded_json_file:
        try:
            json_data = json.load(uploaded_json_file)

            # Load the data into a DataFrame
            df = json_to_dataframe(json_data, term_clause)
        
            html_legend = display_legend()
            components.html(html_legend)

            # Display DataFrame with interactive dropdowns and styling
            html_table = dataframe_to_html_with_dropdowns(df)
            components.html(html_table, height=min(df.shape[0] * 1000, 500), scrolling=True)
            st.divider()
            st.title('Analytics')
            st.markdown('## Overall Accuracy: {}%'.format(overall_accuracy(df)))

            ans = question_wise_accuracy(df)
            # Convert the dictionary to a DataFrame
            
            # Create the DataFrame from the dictionary
            df_question_wise_accuracy = pd.DataFrame.from_dict(ans, orient='index', columns=['Accuracy (%)'])

            # Insert the 'Index' column at the first position
            df_question_wise_accuracy.insert(0, 'Index', range(1, len(df_question_wise_accuracy) + 1))

            # Display the DataFrame in Streamlit
            st.markdown('## Question-Wise Accuracy:')
            st.table(df_question_wise_accuracy)

        except KeyError as e:
            st.warning(f'Key error in JSON structure: {e}. Please ensure the JSON structure is correct or select the corrext context (terms, clauses, obligations).', icon="⚠️")
        except Exception as e:
            st.warning(f'An error occurred: {e}', icon="⚠️")

if __name__ == "__main__":
    main()
