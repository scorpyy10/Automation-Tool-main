import os
import boto3
import json
import re
from dotenv import load_dotenv

from custom_errors import IncorrectContextError

class Validator:
    def __init__(self, term_clause):
        # Load environment variables from .env file
        load_dotenv()

        # Get AWS credentials from environment variables
        self.aws_access_key_id = os.getenv('AWS_ACCESS_KEY_ID')
        self.aws_secret_access_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        self.aws_region = os.getenv('AWS_DEFAULT_REGION')
        
        self.term_clause = term_clause

    def key_value(self):
        if self.term_clause == 'terms':
            key = 'terms'
        elif self.term_clause == 'clauses':
            key = 'clauses'
        else:
            key = 'obligations'
        
        return key
    
    def invokeBedRock(self, context, query, answer, temperature=0.0, top_p=0.0, max_gen_len=512):
        try:
            # MODELID = "meta.llama3-8b-instruct-v1:0"
            MODELID = "meta.llama3-70b-instruct-v1:0"

            prmpt = """
                You are an AI assistant that uses a Chain of Thought (CoT) approach with reflection to answer queries. Follow these steps:
        1. Input will be passed in between <input> tags in json structure where you will get query, context, answer as shown below in between <input> tags.
        2. Your task is to validate weather the answer is correct based on query and context and give back the json response as anwser which include is_correct and reason.
        3. Think through the problem step by step within the <thinking> tags.
        4. Reflect on your thinking to check for any errors or improvements within the <reflection> tags.
        5. Make any necessary adjustments based on your reflection.
        6. Provide your final, concise answer within the <output> tags.
        7. The answer in <output> tag must be in a json form as shown below in between the <output> tags.

 
        Important: The <thinking> and <reflection> sections are for your internal reasoning process only. 
        Do not include any part of the final answer in these sections. 
        The actual response to the query must be entirely contained within the <output> tags.
 
<input>
       {'query':'what is the effective date?', 'context': 'This SALES AGREEMENT (this “Agreement”) is dated as of March 24, 2021, by and among GOOGLE, LLC, a Delaware limited liability company (“Borrower”) each of the financial institutions that is a signatory to this Agreement identified as a “Lender”', 'answer': '24/03/2021'}
</input>
Use the following format for your response:
<thinking>
        The effective date is also known as agreement date which is present in given context.
<reflection>
	The given date March 24, 2021 can be written as DD/MM/YYYY format and it will be 24/03/2021, Which is present in given answer. Therefore answer is correct.
</reflection>
</thinking>
<output>
	{
	'is_correct':true,
	'reason':<reason string>
	}
</output>
 
<input>
       {'query':#_QUERY_#, 'context': #_CONTEXT_#, 'answer': #_ANSWER_#}
</input>
             """

            prmpt = prmpt.replace("#_CONTEXT_#",context).replace("#_QUERY_#",query).replace("#_ANSWER_#", answer)
            # print(prmpt)
            brt = boto3.client(service_name='bedrock-runtime', region_name='us-east-1', aws_access_key_id=self.aws_access_key_id, aws_secret_access_key=self.aws_secret_access_key)
        
            body = {
                "prompt": prmpt.replace("\n\n","\n"),
                "max_gen_len":max_gen_len,
                "temperature": temperature,
                "top_p": top_p,
                "stop":["</output>"]
            }
        
            body_str = json.dumps(body)

            response = brt.invoke_model(body=body_str, modelId=MODELID, accept="application/json", contentType="application/json")
            response_body = json.loads(response.get('body').read())

            # Ensure that only one completion is returned
            if isinstance(response_body, dict) and 'generation' in response_body:
                if isinstance(response_body['generation'], list):
                    # Return the first response if multiple are present
                    return response_body['generation'][0]['text'].strip()
                else:
                    return response_body['generation'].strip()

            # resp_str = response_body.get(llm_response_type)
            # if resp_str is None:
            #     try:
            #         resp_str = response_body['outputs'][0]['text']
            #     except:
            #         try:
            #             resp_str = response_body["content"][0]["text"]
            #         except:
            #             pass
            # dataObj['prompt'] = prmpt
            # if "NO_RESPONSE_FOR_QUERY" in resp_str:
            #     dataObj['response']= ""
            # else:
            #     dataObj['response'] = resp_str.replace("not found","").replace("NOT FOUND","").replace("Not Found","")
            # dataObj['llm_model_name'] = MODELID
            # return dataObj
        except Exception as e:
            print(e)
            # dataObj['response'] = "Something went wrong with LLM request. Please try again later."
            # return dataObj

    def extract_output_json(self, text):
   
        # # Regular expression to match the <output> block
        # output_pattern = re.compile(r"<output>\s*({.*?})", re.DOTALL)
        # output_match = output_pattern.search(text)

        # if output_match:
        #     # Extract the matched output JSON block
        #     output_json_str = output_match.group(1)

        #     # Carefully replace single quotes with double quotes, except those inside double quotes
        #     output_json_str = re.sub(r"(?<!\\)'", '"', output_json_str)

        #     try:
        #         # Parse the string as JSON
        #         output_json = json.loads(output_json_str)
        #         print("Extracted JSON:", output_json)
        #         return output_json
        #     except json.JSONDecodeError as e:
        #         print(f"JSON parsing error: {e}")
        #         output_json = '{"is_correct":"None", "reason":"None"}' 
        #         return json.loads(output_json)
        # else:
        #     print("No output found in the text.")
        #     output_json = '{"is_correct":"NA", "reason":"NA"}' 
        #     return json.loads(output_json)

        # Regular expression to capture is_correct and reason
        pattern = re.compile(r"'is_correct':\s*(true|false)\s*,\s*'reason':\s*([^}]*)")

        # Search for the pattern in the input string
        match = pattern.search(text)

        if match:
            is_correct = match.group(1)  # 'true' or 'false'
            reason = match.group(2).strip().replace('"',"").replace("'","")
            # Construct the dictionary and return it
            output_json = {
                'is_correct': is_correct == 'true',  # Convert to Boolean
                'reason': reason.strip()
            }
            return output_json
        else:
            print("Pattern not found.")
            output_json = '{"is_correct":"NA", "reason":"NA"}' 
            return json.loads(output_json)

    def update_file_name(self, file_path):
        # Split the file path into directory, filename, and extension
        dir_name, file_name = os.path.split(file_path)
        name, ext = os.path.splitext(file_name)
        
        # Create the new file name by adding "updated_" before the original name
        updated_file_name = f"after_validation_{name}{ext}"
        
        # Join the directory and updated file name to get the new file path
        updated_file_path = os.path.join(dir_name, updated_file_name)
        
        return updated_file_path
    # Function to process the JSON data and update it
    def process_json_file(self, file_path):

        # Load the JSON file from the given file path
        with open(file_path, 'r') as infile:
            json_data = json.load(infile)

        key = self.key_value()
        
        try:
            # Loop through the terms/clauses/obligation
            self.validate_using_llm(json_data, key)

            # Optionally, write the updated data back to a JSON file
            output_file_path = self.update_file_name(file_path)
            # output_file_path = r'D:\AI\Testing Automation\updated_jhu_merged_output.json'
            with open(output_file_path, 'w') as outfile:
                json.dump(json_data, outfile, indent=4)

            print(f"Updated JSON saved to {output_file_path}")

            return json_data, None
        except Exception as e:
            return None, str(e)

    def validate_using_llm(self, json_data, key):
        try:
            for term in json_data[key]:
                for term_key, term_content in term.items():
                    questions = term_content.get('questions', [])
                        
                        # Loop through the questions
                    for question_obj in questions:
                        for question, details in question_obj.items():
                            answers = details.get('answers', [])
                                
                                # Loop through the answers and pass the required values to invokeBedRock
                            for answer_obj in answers:
                                context = answer_obj['context']
                                answer = answer_obj['value']

                                    # Call the invokeBedRock method with context, question (as query), and answer
                                response_string = self.invokeBedRock(context, question, answer)
                                print(response_string)
                                result = self.extract_output_json(response_string)

                                    # Add the result (is_correct and reason) to the answer
                                answer_obj['is_correct'] = result['is_correct']
                                answer_obj['reason'] = result['reason']
        except Exception as e:
            raise IncorrectContextError(self.term_clause)

# context = "12th day of April, \n2019 between The Johns Hopkins University (JHU) and I-Tech Mission Private Limited (ITM), \n(collectively, the Parties). This Amendment is governed by the terms and conditions of the \nAgreement and constitute an Amendment thereof. This Amendment is effective as of the 22nd \nday of April, 2020 (the Amendment Effective Date). Unless specifically noted herein, all other \nterms and conditions shall remain in full force and effect, including terms that survive termination \nof the Agreement. WHEREAS, the Parties desire to amend the Agreement as of the Amendment Effective \nDate on "
# query = "when does the term start?"
# answer = "4/12/2019"

# context = "ide by this Quotation for a period of 30 days from the date of submission (22 April 2020) of the quotation, and it shall remain binding upon us and may be accepted at any time before the expiration of that period. Name of authorized representative:  Arun Kapuria"
# query = "who is the signatory authority of the agreement?"
# answer = "Arun Kataria"

# context = "Total Charge by Consultant: $515 per exam"
# query = "what is the total charge/amount by vendor/ consultant?"
# answer = "515"
# validator = Validator()
# response = validator.invokeBedRock(context, query, answer)
# # print(response)
# output = validator.extract_output_json(response)
# print(output)

# Example usage
# file_path = r'D:\AI\Testing Automation\jhu_merged_output.json'  # Replace with the actual path of your JSON file
# updated_json_data = validator.process_json_file(file_path)

