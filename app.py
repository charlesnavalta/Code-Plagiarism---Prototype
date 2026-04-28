import os
import ast
import javalang  # Ensure this is installed: pip install javalang
from flask import Flask, render_template, request
from werkzeug.utils import secure_filename
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)

# Configure upload folder
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ==============================
# PYTHON AST TOKENIZER
# ==============================
class ASTTokenExtractor(ast.NodeVisitor):
    """
    Traverses the Python AST in Depth-First Search (DFS) order.
    Guarantees tokens match the actual execution flow.
    """
    def __init__(self):
        self.tokens = []

    def generic_visit(self, node):
        node_type = type(node).__name__
        
        # Normalize identifiers to focus on structure
        if isinstance(node, ast.Name): 
            self.tokens.append("Name_ID")
        elif isinstance(node, ast.Constant): 
            self.tokens.append("Constant_CONST")
        elif isinstance(node, ast.FunctionDef): 
            self.tokens.append("FunctionDef_FUNC")
        elif isinstance(node, ast.Call): 
            self.tokens.append("Call_CALL")
        elif isinstance(node, ast.ClassDef): 
            self.tokens.append("ClassDef_CLASS")
        else: 
            self.tokens.append(node_type)
            
        # Continue traversing down the tree to children nodes
        ast.NodeVisitor.generic_visit(self, node)

def get_python_ast_tokens(content):
    try:
        tree = ast.parse(content)
        extractor = ASTTokenExtractor()
        extractor.visit(tree)
        return extractor.tokens
    except SyntaxError:
        return []

# ==============================
# JAVA AST TOKENIZER
# ==============================
def get_java_ast_tokens(content):
    """
    Parses Java code and maps its AST nodes to match the Python token naming convention
    so the TF-IDF vectorizer can compare them seamlessly.
    """
    try:
        tree = javalang.parse.parse(content)
        tokens = []
        
        for path, node in tree:
            node_type = type(node).__name__
            
            # Map Java nodes to your established generic tokens
            if isinstance(node, javalang.tree.VariableDeclarator) or isinstance(node, javalang.tree.MemberReference):
                tokens.append("Name_ID")
            elif isinstance(node, javalang.tree.Literal):
                tokens.append("Constant_CONST")
            elif isinstance(node, javalang.tree.MethodDeclaration):
                tokens.append("FunctionDef_FUNC")
            elif isinstance(node, javalang.tree.MethodInvocation):
                tokens.append("Call_CALL")
            elif isinstance(node, javalang.tree.ClassDeclaration):
                tokens.append("ClassDef_CLASS")
            else:
                tokens.append(node_type)
                
        return tokens
    except (javalang.parser.JavaSyntaxError, javalang.tokenizer.LexerError):
        return []

# ==============================
# DOCUMENT BUILDER
# ==============================
def code_to_document(code, filename):
    """
    Routes the code to the correct parser based on file extension,
    then converts AST tokens into a flat, space-separated string.
    """
    if filename.endswith('.java'):
        tokens = get_java_ast_tokens(code)
    else:
        # Default to Python parsing for .py and .txt
        tokens = get_python_ast_tokens(code)
        
    return " ".join(tokens)

# ==============================
# MAIN ROUTE
# ==============================
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'submissions' not in request.files:
            return "No files uploaded", 400

        files = request.files.getlist('submissions')
        file_data = []

        # 1. Pre-process all files in the batch
        for file in files:
            if file.filename == '':
                continue
            
            filename = secure_filename(file.filename)
            path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(path)
            
            with open(path, 'r', encoding="utf-8", errors="ignore") as f:
                content = f.read()
                
                # Pass the filename so the system knows which parser to use
                doc = code_to_document(content, filename)
                
                if doc.strip(): # Ensure the document isn't empty
                    file_data.append({"name": filename, "doc": doc})

        if len(file_data) < 2:
            return render_template('index.html', file_count=len(file_data), results=[], error="At least 2 valid Python or Java files are required.")

        # 2. Global Batch Vectorization
        documents = [f['doc'] for f in file_data]
        filenames = [f['name'] for f in file_data]

        # TF-IDF handles the 4-gram sliding window
        vectorizer = TfidfVectorizer(ngram_range=(4, 4), sublinear_tf=True)
        
        try:
            tfidf_matrix = vectorizer.fit_transform(documents)
            sim_matrix = cosine_similarity(tfidf_matrix)

            results = []
            for i in range(len(filenames)):
                for j in range(i + 1, len(filenames)):
                    score = round(sim_matrix[i][j] * 100, 2)
                    
                    if score > 0:
                        results.append({
                            "file1": filenames[i],
                            "file2": filenames[j],
                            "score": score
                        })

            results.sort(key=lambda x: x['score'], reverse=True)
            return render_template('index.html', file_count=len(file_data), results=results)

        except ValueError:
            # Catch error if files are too small to generate a 4-gram
            return render_template('index.html', file_count=len(file_data), results=[], error="Files are too short for structural analysis.")
        except Exception as e:
            return f"Error during analysis: {str(e)}", 500

    return render_template('index.html', file_count=0, results=[])

if __name__ == '__main__':
    app.run(debug=True, port=5000)