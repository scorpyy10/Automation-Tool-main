import os
import json

from custom_errors import IncorrectContextError

class BatchContractExecutor:
    def __init__(self, folder_path, output_file, term_clause):
        self.folder_path = folder_path
        self.output_file = output_file
        self.term_clause = term_clause

    def get_json_files(self):
        """Get a list of JSON files in the specified folder."""
        files_not_to_consider = ['merged_output_terms.json', 'merged_output_clauses.json', 'merged_output_obligations.json', 'after_validation_merged_output_terms.json', 'after_validation_merged_output_clauses.json', 'after_validation_merged_output_obligations.json']
        return [f for f in os.listdir(self.folder_path) if f.endswith('.json') and f not in files_not_to_consider]

    def read_json_file(self, file_path):
        """Read JSON data from a file."""
        with open(file_path, 'r', encoding='utf-8') as file:
            return json.load(file)

    def process_term(self, term):
        """Process individual term and return a question-answer data structure."""
        question_key = term.get('query', '')
        term_name = term.get('key', '')
        question_data = {
            question_key: {
                'term': term_name,
                'answers': []
            }
        }
        
        # Extract values from each term to populate the answers
        for value in term.get('values', []):
            answer_data = {
                'value': value.get('processed_value', ''),
                'context': value.get('raw_text', ''),
                'confidence':value.get('confidence','')
            }
            question_data[question_key]['answers'].append(answer_data)
        
        return question_data

    def process_clause(self, clause):
        """Process individual term and return a question-answer data structure."""
        question_key = clause.get('query', '')
        clause_name = clause.get('clausetype', '')
        question_data = {
            question_key: {
                'clause': clause_name,
                'answers': []
            }
        }
        
        # Extract values from each clause to populate the answers
        answer_data = {
            'value': clause.get('clausetext', ''),
            'context': clause.get('raw_text', ''),
            'confidence':clause.get('confidence','')
        }
        question_data[question_key]['answers'].append(answer_data)
        
        return question_data

    def process_obligation(self, obligation):
        """Process individual obligation and return a question-answer data structure."""
        question_key = obligation.get('llm_query', '')
        obligation_name = obligation.get('clausetype', '')
        question_data = {
            question_key: {
                'obligation': obligation_name,
                'answers': []
            }
        }
        
        # Extract values from each obligation to populate the answers
        answer_data = {
            'value': obligation.get('clause', ''),
            'context': obligation.get('text', ''),
            'confidence':obligation.get('confidence','')
        }
        question_data[question_key]['answers'].append(answer_data)
        
        return question_data

    def process_contract_data(self, contract_name, data):
        """Process contract data to generate a structured dictionary."""
        contract_data = {
            contract_name: {
                'questions': []
            }
        }
        
        # Extract terms/clauses/obligation and create question-answer pairs
        key = self.key_value()
        try:
            if key == 'terms':
                for term in data.get(key, []):
                    question_data = self.process_term(term)
                    contract_data[contract_name]['questions'].append(question_data)
            elif key == 'clauses':
                for clause in data.get(key, []):
                    question_data = self.process_clause(clause)
                    contract_data[contract_name]['questions'].append(question_data)
            else:
                for obligation in data:
                    question_data = self.process_obligation(obligation)
                    contract_data[contract_name]['questions'].append(question_data)
        except Exception as e:
            raise IncorrectContextError(self.term_clause)

        
        return contract_data

    def write_json_file(self, data):
        """Write JSON data to a file."""
        with open(self.output_file, 'w') as outfile:
            json.dump(data, outfile, indent=4)

    def key_value(self):
        if self.term_clause == 'terms':
            key = 'terms'
        elif self.term_clause == 'clauses':
            key = 'clauses'
        else:
            key = 'obligations'
        
        return key
    
    def restructure_json(self, input_data):
        key = self.key_value()
        for obligation in input_data[key]:
            for contract_name, contract_info in obligation.items():
                questions = contract_info["questions"]
                # Dictionary to group answers by question text
                question_groups = {}
                for question in questions:
                    for question_text, details in question.items():
                        if question_text not in question_groups:
                            question_groups[question_text] = {
                                key.removesuffix('s'): details[key.removesuffix('s')],
                                "answers": []
                            }
                        # Extend the answers list
                        question_groups[question_text]["answers"].extend(details["answers"])
                
                # Clear the original questions and repopulate with grouped data
                contract_info["questions"] = []
                for question_text, details in question_groups.items():
                    contract_info["questions"].append({
                        question_text: {
                            key.removesuffix('s'): details[key.removesuffix('s')],
                            "answers": details["answers"]
                        }
                    })

        return input_data


    def process_json_files(self):
        """Main function to process JSON files and create the final JSON structure."""
        try:
            key = self.key_value()
            final_structure = {key: []}
            
            # Get all the JSON files from the folder
            json_files = self.get_json_files()
            
            for json_file in json_files:
                file_path = os.path.join(self.folder_path, json_file)
                data = self.read_json_file(file_path)
                
                # Generate a unique key based on the contract information
                contract_name = os.path.splitext(json_file)[0]
                contract_data = self.process_contract_data(contract_name, data)
                
                final_structure[key].append(contract_data)
            
            if self.term_clause == 'obligations' or self.term_clause == 'clauses':
                final_structure = self.restructure_json(final_structure)

            # Write the final JSON structure to a new file
            self.write_json_file(final_structure)
            print(f'New JSON file created at: {self.output_file}')
            return None
        except Exception as e:
            return str(e)

# Usage
# folder_path = r'D:\AI\Testing Automation\jhu_json'
# output_file = r'D:\AI\Testing Automation\jhu_merged_output.json'
# executor = BatchContractExecutor(folder_path, output_file)
# executor.process_json_files()
