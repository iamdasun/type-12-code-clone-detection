class Normalizer:
    def __init__(self):
        # Tree-sitter node types mapping for Type-2 normalization
        self.TYPE_MAP = {
            'identifier': 'ID',
            'type_identifier': 'ID',
            'field_access': 'ID', # often composed of identifiers, but leaf nodes are identifiers usually. 
                                  # If tree-sitter returns complex nodes, we rely on leaf traversal in tokenizer.
            'string_literal': 'STR',
            'character_literal': 'STR',
            'decimal_integer_literal': 'NUM',
            'decimal_floating_point_literal': 'NUM',
            'hex_integer_literal': 'NUM',
            'binary_integer_literal': 'NUM',
            # Add more specific java literal types if needed.
            # Tree-sitter-java uses specific names like 'decimal_integer_literal'.
        }
    
    def normalize_tokens(self, tokens, types):
        """
        Normalizes a list of tokens based on their types.
        Args:
            tokens (list): List of token strings.
            types (list): List of token types.
        Returns:
            list: List of normalized tokens.
        """
        if len(tokens) != len(types):
            raise ValueError("Tokens and types lists must be of the same length.")
        
        normalized = []
        for token, token_type in zip(tokens, types):
            # Check if type needs normalization
            if token_type in self.TYPE_MAP:
                normalized.append(self.TYPE_MAP[token_type])
            elif 'identifier' in token_type: # Catch-all for other identifiers
                 normalized.append('ID')
            elif 'literal' in token_type and 'string' in token_type:
                 normalized.append('STR')
            elif 'literal' in token_type:
                 normalized.append('NUM')
            else:
                # Keep keywords, operators, separators as is
                normalized.append(token)
        
        return normalized

    def normalize_block(self, block_data):
        """
        Normalizes a code block dictionary in-place or returns a new one.
        """
        norm_tokens = self.normalize_tokens(block_data['tokens'], block_data['token_types'])
        
        # Create a copy or update
        return {
            "block_id": block_data.get('block_id'), # Might not be assigned yet
            "file_path": block_data['file_path'],
            "method_name": block_data['method_name'],
            "start_line": block_data['start_line'],
            "end_line": block_data['end_line'],
            "normalized_tokens": norm_tokens,
            "raw_tokens": block_data['tokens']
        }
