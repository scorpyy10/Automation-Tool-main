class EndpointContextMismatchError(Exception):
    """Raised when entered endpoint does match with context (terms,clause or obligations)."""
    def __init__(self, api_endpoint, term_clause, message="Entered endpoint does match with context (terms,clause or obligations)"):
        self.term_clause = term_clause
        self.api_endpoint = api_endpoint
        self.message = f"{message} Mismatch: {term_clause, api_endpoint}. Either change '{term_clause}' or '{api_endpoint}'."
        super().__init__(self.message)

class IncorrectContextError(Exception):
    """Raised when entered context is incorrect(terms,clause or obligations) as per json files."""
    def __init__(self, term_clause, message="Entered context is incorrect(terms,clause or obligations) as per json files"):
        self.term_clause = term_clause
        self.message = f"{message} Incorrect context: {term_clause}. Change this context '{term_clause}'."
        super().__init__(self.message)