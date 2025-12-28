import os
from tokenizer.treesitter_utils import get_java_parser, get_java_language

class JavaTokenizer:
    def __init__(self):
        self.parser = get_java_parser()
        self.language = get_java_language()
        
    def tokenize_file(self, file_path):
        """
        Reads a Java file and returns a list of method dictionaries.
        """
        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                code = f.read()
            return self.extract_methods(code, file_path)
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            return []

    def extract_methods(self, code, file_path):
        tree = self.parser.parse(bytes(code, "utf8"))
        root_node = tree.root_node
        methods = []
        
        # Traverse for method_declaration and constructor_declaration
        stack = [root_node]
        while stack:
            node = stack.pop()
            
            if node.type in ['method_declaration', 'constructor_declaration']:
                if self._is_valid_method(node):
                    method_data = self._process_method_node(node, code, file_path)
                    if method_data:
                        methods.append(method_data)
            
            # Continue traversal
            for child in node.children:
                stack.append(child)
                
        return methods

    def _is_valid_method(self, node):
        # Ignore abstract methods or interface methods without body
        # Usually they don't have a 'body' child block
        has_body = False
        for child in node.children:
            if child.type == 'block' or child.type == 'constructor_body':
                has_body = True
                break
        return has_body

    def _process_method_node(self, node, code, file_path):
        # Extract name
        method_name = "unknown"
        if node.type == 'method_declaration':
            # name is usually a child with type 'identifier'
            for child in node.children:
                if child.type == 'identifier':
                    method_name = code[child.start_byte:child.end_byte]
                    break
        elif node.type == 'constructor_declaration':
             for child in node.children:
                if child.type == 'identifier':
                    method_name = code[child.start_byte:child.end_byte]
                    break
        
        # Extract tokens
        tokens = []
        
        # Depth first traversal of the method node to get tokens
        # We want leaf nodes that are NOT comments
        
        def traverse_tokens(n):
            if not n.children:
                # Leaf node
                token_type = n.type
                token_text = code[n.start_byte:n.end_byte]
                
                # Filter comments
                if 'comment' in token_type:
                    return
                # Filter whitespace (tree-sitter usually doesn't emit pure whitespace nodes unless configured, 
                # but valid tokens are what's matched by grammar)
                
                # We save raw text and type
                tokens.append((token_text, token_type))
            else:
                for child in n.children:
                    traverse_tokens(child)
        
        traverse_tokens(node)
        
        return {
            "file_path": file_path,
            "method_name": method_name,
            "start_line": node.start_point[0] + 1,
            "end_line": node.end_point[0] + 1,
            "tokens": [t[0] for t in tokens], # List of token strings
            "token_types": [t[1] for t in tokens] # List of token types for normalization
        }
