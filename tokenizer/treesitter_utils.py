import tree_sitter_java as tsjava
from tree_sitter import Language, Parser

def get_java_parser():
    """
    Returns a configured Tree-sitter parser for Java.
    """
    JAVA_LANGUAGE = Language(tsjava.language())
    parser = Parser(JAVA_LANGUAGE)
    return parser

def get_java_language():
    """
    Returns the Java language object.
    """
    return Language(tsjava.language())
