import requests
import base64
import time
import os
import json
import pandas as pd

from custom_errors import EndpointContextMismatchError

class AIExtract:
    def __init__(self, base_folder_path, json_response_path, api_endpoint, config_name, term_clause):
        self.base_folder_path = base_folder_path
        self.json_response_path = json_response_path
        self.DEFAULT_API_USERNAME = "aavenir_api_user"
        self.DEFAULT_API_PASSWORD = "A@venir_api"
        self.api_endpoint = api_endpoint
        self.config_name = config_name
        self.term_clause = term_clause

    def get_token(self):
        """
        Get an authentication token from the API.
        """
        response = requests.post(self.api_endpoint + '/api/token/', data={
            "username": self.DEFAULT_API_USERNAME,
            "password": self.DEFAULT_API_PASSWORD
        }, timeout=15000)
        resp_token = response.json()
        return resp_token['access']

    def invokeAPI(self, en_data, token, config_name, filetype='docx', term_clause='terms'):
        """
        Invoke the API with the given data and token, and get the response for the specified term clause.
        """
        request_body = {}
        resp = None

        request_body["data"] = en_data
        request_body["config_name"] = config_name
        request_body["debugger"] = "true"

        if filetype == "pdf":
            request_body["extension"] = "pdf"
        
        try:
            if term_clause == 'terms':
                response = requests.post(self.api_endpoint + '/terms/', json=request_body, headers={'Authorization': 'Bearer ' + token}, timeout=15000)
            elif term_clause == 'clauses':
                response = requests.post(self.api_endpoint + '/clauses/', json=request_body, headers={'Authorization': 'Bearer ' + token}, timeout=15000)
            else:
                response = requests.post(self.api_endpoint + '/obligations/', json=request_body, headers={'Authorization': 'Bearer ' + token}, timeout=15000)
            
            print(response.elapsed.total_seconds())
            resp = response.json()
        except Exception as e:
            raise EndpointContextMismatchError(self.api_endpoint, term_clause)
        
        return resp

    def write_json(self, response, filename, term_clause='terms'):
        """
        Write the API response to a JSON file.
        """
        ext = ''
        if term_clause == 'terms':
            ext = 'terms'
        elif term_clause == 'clauses':
            ext = 'clauses'
        else:
            ext = 'obligations'

        file_path = self.json_response_path
        with open(os.path.join(file_path, os.path.splitext(filename)[0] + "_" + ext + ".json"), "w", encoding='utf-8') as f:
            json.dump(response, fp=f, ensure_ascii=False, indent=4)

    def get_base64(self, filepath):
        """
        Convert a file to a base64-encoded string.
        """
        with open(filepath, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def get_extension(self, f):
        """
        Get the file extension for the provided file.
        """
        if os.path.splitext(f)[1] == '.pdf':
            return 'pdf'
        if os.path.splitext(f)[1] == '.docx':
            return 'docx'
        return None

    def main(self):
        # Process files in the base folder
        for f in os.listdir(self.base_folder_path):
            if f.endswith('.pdf') or f.endswith('.docx'):
                try:
                    token = self.get_token()
                    print(f)
                    en_data = self.get_base64(os.path.join(self.base_folder_path, f))
                    extension = self.get_extension(f)
                    response = self.invokeAPI(en_data, token, self.config_name, extension, term_clause=self.term_clause)
                    self.write_json(response, f, term_clause=self.term_clause)
                    
                except Exception as e:
                    return None, str(e)
                
        return None, None

